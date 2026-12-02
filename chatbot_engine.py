"""
College FAQ Chatbot Engine
Powered by Python, NLTK, scikit-learn TF-IDF, and Cosine Similarity.
"""

from pathlib import Path
import logging
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from nlp.preprocessor import NLPPreprocessor

logger = logging.getLogger(__name__)

# Base paths
BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DATA_PATH = BASE_DIR / "data" / "college_faq.csv"

# Minimum cosine similarity threshold to consider a match confident
DEFAULT_SIMILARITY_THRESHOLD = 0.20


class CollegeChatbot:
    """
    Intelligent College FAQ Chatbot matching queries against a knowledge base
    using NLTK preprocessing, TF-IDF vectorization, and Cosine Similarity.
    """

    def __init__(self, data_path=None, threshold=DEFAULT_SIMILARITY_THRESHOLD):
        self.data_path = Path(data_path) if data_path else DEFAULT_DATA_PATH
        self.threshold = threshold
        self.preprocessor = NLPPreprocessor()
        self.faq_df = None
        self.vectorizer = None
        self.tfidf_matrix = None
        self.preprocessed_corpus = []
        self.corpus_token_sets = []

        self._load_and_train()

    def _load_and_train(self):
        """Loads FAQ CSV and fits TF-IDF Vectorizer."""
        if not self.data_path.exists():
            raise FileNotFoundError(f"FAQ dataset file not found at: {self.data_path}")

        self.faq_df = pd.read_csv(self.data_path).fillna("")

        required_cols = {"question", "answer", "category"}
        if not required_cols.issubset(self.faq_df.columns):
            raise ValueError(f"FAQ dataset must contain columns: {required_cols}")

        self.faq_df["question"] = self.faq_df["question"].astype(str).str.strip()
        self.faq_df["answer"] = self.faq_df["answer"].astype(str).str.strip()
        self.faq_df["category"] = self.faq_df["category"].astype(str).str.strip()

        # Build corpus with emphasized question tokens, keywords, and answer context
        corpus = []
        token_sets = []
        for _, row in self.faq_df.iterrows():
            q_clean = self.preprocessor.preprocess_text(row["question"])
            kw = row.get("keywords", "")
            kw_clean = self.preprocessor.preprocess_text(str(kw)) if kw else ""
            ans_clean = self.preprocessor.preprocess_text(row["answer"][:140])
            
            # Question is heavily weighted (repeated 3x) alongside keywords and answer snippets
            combined = f"{q_clean} {q_clean} {q_clean} {kw_clean} {kw_clean} {ans_clean}".strip()
            corpus.append(combined if combined else q_clean)
            
            # Save token set for keyword overlap verification
            combined_tokens = set(combined.split())
            token_sets.append(combined_tokens)

        self.preprocessed_corpus = corpus
        self.corpus_token_sets = token_sets

        # Train TF-IDF Vectorizer
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 3),
            sublinear_tf=True,
            norm="l2",
            min_df=1
        )
        self.tfidf_matrix = self.vectorizer.fit_transform(self.preprocessed_corpus)

        logger.info(
            f"Trained CollegeChatbot on {len(self.faq_df)} FAQs. "
            f"Vocabulary size: {len(self.vectorizer.vocabulary_)} terms."
        )

    def get_answer(self, user_question: str) -> dict:
        """
        Takes a student's question, computes cosine similarity against
        all knowledge base items, and returns the best matching answer or fallback.
        """
        raw_query = str(user_question or "").strip()

        if not raw_query:
            return {
                "success": False,
                "answer": "Please ask a question! For instance: 'How can I apply for admission?' or 'What are the hostel rules?'",
                "category": "General",
                "matched_question": "",
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "is_fallback": True,
                "suggestions": self.get_sample_suggestions(limit=4)
            }

        # Preprocess the user's query
        processed_query = self.preprocessor.preprocess_text(raw_query)
        if not processed_query:
            processed_query = self.preprocessor.clean(raw_query)

        query_tokens = set(processed_query.split())

        # Vectorize user query
        query_vec = self.vectorizer.transform([processed_query])

        # Compute cosine similarities
        similarities = cosine_similarity(query_vec, self.tfidf_matrix).flatten()

        best_index = int(np.argmax(similarities))
        raw_best_score = float(similarities[best_index])

        # Check token overlap ratio to avoid single accidental token matches on long irrelevant queries
        matched_tokens = query_tokens & self.corpus_token_sets[best_index]
        overlap_count = len(matched_tokens)
        query_token_count = len(query_tokens)

        adjusted_score = raw_best_score
        # If user asked a multi-word query (>= 4 words) and only 1 token overlapped, discount score
        if query_token_count >= 4 and overlap_count <= 1:
            adjusted_score = adjusted_score * 0.4
        elif overlap_count == 0:
            adjusted_score = 0.0

        confidence_percent = round(adjusted_score * 100, 1)

        # Get top candidate questions for suggestions
        sorted_indices = np.argsort(similarities)[::-1]
        top_candidates = []
        for idx in sorted_indices[:5]:
            if idx != best_index and similarities[idx] > 0.05:
                top_candidates.append(self.faq_df.iloc[int(idx)]["question"])

        # Check threshold
        if adjusted_score < self.threshold:
            fallback_suggestions = top_candidates if top_candidates else self.get_sample_suggestions(limit=4)
            return {
                "success": True,
                "answer": (
                    "I couldn't find an exact answer in our college records for your query. "
                    "You might find one of the related questions below helpful, or please reach out to the "
                    "Student Helpdesk at **support@college.edu** / **+91-11-2659-1000**."
                ),
                "category": "Unmatched",
                "matched_question": self.faq_df.iloc[best_index]["question"] if adjusted_score > 0.12 else "",
                "confidence": adjusted_score,
                "confidence_percent": confidence_percent,
                "is_fallback": True,
                "suggestions": fallback_suggestions[:3]
            }

        # Strong match found
        matched_row = self.faq_df.iloc[best_index]
        matched_category = matched_row["category"]

        # Gather related questions from the same category
        category_faqs = self.faq_df[
            (self.faq_df["category"] == matched_category) & 
            (self.faq_df.index != best_index)
        ]["question"].tolist()

        related_suggestions = []
        for c in top_candidates:
            if c not in related_suggestions:
                related_suggestions.append(c)
        for q in category_faqs:
            if len(related_suggestions) >= 3:
                break
            if q not in related_suggestions:
                related_suggestions.append(q)

        return {
            "success": True,
            "answer": matched_row["answer"],
            "category": matched_category,
            "matched_question": matched_row["question"],
            "confidence": adjusted_score,
            "confidence_percent": confidence_percent,
            "is_fallback": False,
            "suggestions": related_suggestions[:3]
        }

    def get_categories(self) -> list[dict]:
        """Returns unique categories and their question counts."""
        counts = self.faq_df["category"].value_counts()
        return [
            {"name": cat, "count": int(count)}
            for cat, count in counts.items()
        ]

    def get_faqs_by_category(self, category: str = None) -> list[dict]:
        """Returns all FAQs or filtered by category."""
        if category and category.lower() != "all":
            filtered = self.faq_df[self.faq_df["category"].str.lower() == category.lower()]
        else:
            filtered = self.faq_df

        results = []
        for _, row in filtered.iterrows():
            results.append({
                "id": int(row.get("id", 0)) if "id" in row else 0,
                "question": row["question"],
                "answer": row["answer"],
                "category": row["category"]
            })
        return results

    def get_sample_suggestions(self, limit: int = 6) -> list[str]:
        """Returns diverse sample questions across categories."""
        samples = [
            "How can I apply for undergraduate (UG) admission?",
            "What is the minimum attendance requirement to appear in semester exams?",
            "What are the placement statistics and top recruiters visiting the campus?",
            "What is the annual tuition fee and fee structure for B.Tech?",
            "When are the end-semester examinations conducted?",
            "What are the central library working hours?",
            "What are the hostel in-times and curfew rules?",
            "Where is the campus health center and what medical facilities are available?"
        ]
        return samples[:limit]

    def get_stats(self) -> dict:
        """Returns engine statistics."""
        return {
            "total_faqs": len(self.faq_df),
            "total_categories": int(self.faq_df["category"].nunique()),
            "vocabulary_size": len(self.vectorizer.vocabulary_) if self.vectorizer else 0,
            "categories": self.faq_df["category"].unique().tolist(),
            "threshold": self.threshold
        }
