"""
NLP Preprocessor Module
Handles tokenization, stopword removal, lemmatization, and academic synonym normalization
using NLTK with resilient fallbacks.
"""

import re
import logging

logger = logging.getLogger(__name__)

# Attempt to load NLTK
NLTK_AVAILABLE = False
try:
    import nltk
    from nltk.corpus import stopwords
    from nltk.tokenize import word_tokenize
    from nltk.stem import WordNetLemmatizer

    try:
        _stop_words = set(stopwords.words("english"))
    except LookupError:
        nltk.download("stopwords", quiet=True)
        _stop_words = set(stopwords.words("english"))

    try:
        _lemmatizer = WordNetLemmatizer()
        _lemmatizer.lemmatize("testing")
    except LookupError:
        nltk.download("wordnet", quiet=True)
        nltk.download("omw-1.4", quiet=True)
        _lemmatizer = WordNetLemmatizer()

    try:
        nltk.word_tokenize("hello world")
    except LookupError:
        nltk.download("punkt", quiet=True)
        nltk.download("punkt_tab", quiet=True)

    NLTK_AVAILABLE = True
except Exception as e:
    logger.warning(f"NLTK fallback active: {e}")
    NLTK_AVAILABLE = False


# Lightweight fallback stop words
FALLBACK_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between",
    "both", "but", "by", "can't", "cannot", "could", "couldn't", "did", "didn't", "do",
    "does", "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from",
    "further", "had", "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "he'd",
    "he'll", "he's", "her", "here", "here's", "hers", "herself", "him", "himself", "his",
    "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it",
    "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself",
    "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our",
    "ours", "ourselves", "out", "over", "own", "same", "shan't", "she", "she'd", "she'll",
    "she's", "should", "shouldn't", "so", "some", "such", "than", "that", "that's", "the",
    "their", "theirs", "them", "themselves", "then", "there", "there's", "these", "they",
    "they'd", "they'll", "they're", "they've", "this", "those", "through", "to", "too",
    "under", "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're",
    "we've", "were", "weren't", "what's", "when's", "where's", "which", "while", "who's",
    "whom", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're",
    "you've", "your", "yours", "yourself", "yourselves"
}

# Domain Canonical Normalizations (Maps variations into canonical college terminology)
SYNONYM_MAP = {
    "examinations": "exam",
    "examination": "exam",
    "exams": "exam",
    "timetables": "schedule",
    "timetable": "schedule",
    "datesheet": "schedule",
    "datesheets": "schedule",
    "fees": "fee",
    "tuitions": "fee",
    "tuition": "fee",
    "hostels": "hostel",
    "dorm": "hostel",
    "dorms": "hostel",
    "dormitory": "hostel",
    "canteens": "mess",
    "canteen": "mess",
    "cafeteria": "mess",
    "courses": "course",
    "classes": "class",
    "grades": "grade",
    "scores": "grade",
    "admissions": "admission",
    "applications": "application",
    "applies": "apply",
    "applying": "apply",
    "recruiters": "recruiter",
    "recruitment": "placement",
    "placements": "placement",
    "packages": "package",
    "salaries": "salary",
    "certifications": "certificate",
    "certificates": "certificate",
    "curfews": "curfew",
    "libraries": "library",
    "doctors": "doctor",
    "clinics": "clinic",
    "counselors": "counselor",
    "counselling": "counseling"
}


class NLPPreprocessor:
    """
    NLP Preprocessor providing tokenization, stopword filtering,
    lemmatization, and college domain normalization.
    """

    def __init__(self, use_lemmatization=True, remove_stopwords=True):
        self.use_lemmatization = use_lemmatization
        self.remove_stopwords = remove_stopwords
        self.lemmatizer = _lemmatizer if NLTK_AVAILABLE else None
        self.stop_words = _stop_words if NLTK_AVAILABLE else FALLBACK_STOPWORDS

    def clean(self, text: str) -> str:
        """Lowercases and cleans input text."""
        if not text or not isinstance(text, str):
            return ""
        text = text.lower().strip()
        text = re.sub(r"https?://\S+|www\.\S+", "", text)
        text = re.sub(r"[^a-zA-Z0-9\s]", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text

    def tokenize(self, text: str) -> list[str]:
        """Tokenizes text into word tokens."""
        cleaned = self.clean(text)
        if not cleaned:
            return []

        if NLTK_AVAILABLE:
            try:
                tokens = word_tokenize(cleaned)
            except Exception:
                tokens = re.findall(r"\b[a-zA-Z0-9]+\b", cleaned)
        else:
            tokens = re.findall(r"\b[a-zA-Z0-9]+\b", cleaned)

        return tokens

    def process_tokens(self, tokens: list[str]) -> list[str]:
        """Filters stopwords, lemmatizes, and normalizes domain synonyms."""
        processed = []
        for token in tokens:
            if not token or len(token) < 2:
                continue

            # Apply domain normalization first
            token = SYNONYM_MAP.get(token, token)

            # Filter stopwords
            if self.remove_stopwords and token in self.stop_words:
                continue

            # Lemmatize
            if self.use_lemmatization and self.lemmatizer:
                try:
                    lemma = self.lemmatizer.lemmatize(token, pos="n")
                    lemma = self.lemmatizer.lemmatize(lemma, pos="v")
                    token = lemma
                except Exception:
                    pass

            # Apply domain normalization again on lemmatized word
            token = SYNONYM_MAP.get(token, token)

            processed.append(token)
        return processed

    def preprocess_text(self, text: str) -> str:
        """Runs the entire NLP pipeline and returns cleaned, space-joined string."""
        tokens = self.tokenize(text)
        processed_tokens = self.process_tokens(tokens)
        return " ".join(processed_tokens)


_default_preprocessor = NLPPreprocessor()


def clean_text(text: str) -> str:
    return _default_preprocessor.preprocess_text(text)
