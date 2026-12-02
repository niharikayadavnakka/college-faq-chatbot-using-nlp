"""
Test Suite for College FAQ Chatbot Using NLP
Validates NLTK preprocessing, TF-IDF cosine similarity engine,
fallback logic, and all Flask web/API endpoints.
"""

import unittest
import json
from chatbot_engine import CollegeChatbot
from nlp.preprocessor import NLPPreprocessor
from app import app


class TestCollegeChatbotNLP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preprocessor = NLPPreprocessor()
        cls.bot = CollegeChatbot()
        cls.client = app.test_client()

    # ----------------------------------------------------
    # 1. NLP Preprocessing Tests
    # ----------------------------------------------------
    def test_preprocessor_tokenization_and_lemmatization(self):
        sample = "Students are applying for college admissions and examinations!"
        processed = self.preprocessor.preprocess_text(sample)
        # Should lowercase, remove punctuation, filter stopwords, lemmatize and map to domain term
        self.assertIn("student", processed)
        self.assertIn("apply", processed)
        self.assertIn("admission", processed)
        self.assertIn("exam", processed)
        self.assertNotIn("are", processed)
        self.assertNotIn("for", processed)

    def test_preprocessor_handles_empty_and_special_chars(self):
        self.assertEqual(self.preprocessor.preprocess_text(""), "")
        self.assertEqual(self.preprocessor.preprocess_text("   "), "")
        self.assertEqual(self.preprocessor.preprocess_text("!@#$%^&*()"), "")

    # ----------------------------------------------------
    # 2. Knowledge Base & Dataset Tests
    # ----------------------------------------------------
    def test_faq_dataset_size(self):
        """Must have at least 50 sample college FAQs."""
        total_faqs = len(self.bot.faq_df)
        self.assertGreaterEqual(
            total_faqs, 50,
            f"Expected at least 50 FAQs, but found {total_faqs}"
        )
        print(f"\n[Test Pass] Total FAQs in knowledge base: {total_faqs}")

    def test_faq_categories(self):
        """Ensure core college categories are present."""
        categories = set(self.bot.faq_df["category"].unique())
        expected_categories = {
            "Admissions", "Academics", "Examinations",
            "Fees & Financial Aid", "Placements & Internships",
            "Hostel & Campus Life", "Library & IT Services",
            "Student Support & Health"
        }
        for cat in expected_categories:
            self.assertIn(cat, categories, f"Missing expected category: {cat}")

    # ----------------------------------------------------
    # 3. TF-IDF & Cosine Similarity NLP Matching Tests
    # ----------------------------------------------------
    def test_admissions_question_matching(self):
        result = self.bot.get_answer("How do I apply for admission to college?")
        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["category"], "Admissions")
        self.assertGreater(result["confidence"], 0.20)
        self.assertIn("portal", result["answer"].lower())

    def test_attendance_question_matching(self):
        result = self.bot.get_answer("What is the minimum attendance requirement for exams?")
        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["category"], "Academics")
        self.assertIn("75%", result["answer"])

    def test_placements_question_matching(self):
        result = self.bot.get_answer("Tell me about placement package and top recruiters")
        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["category"], "Placements & Internships")
        self.assertIn("package", result["answer"].lower())

    def test_hostel_question_matching(self):
        result = self.bot.get_answer("What are the hostel curfew and in-time rules?")
        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["category"], "Hostel & Campus Life")
        self.assertIn("9:30 pm", result["answer"].lower())

    def test_library_question_matching(self):
        result = self.bot.get_answer("What time does the library close?")
        self.assertFalse(result["is_fallback"])
        self.assertEqual(result["category"], "Library & IT Services")
        self.assertIn("library", result["answer"].lower())

    # ----------------------------------------------------
    # 4. Fallback Logic Tests
    # ----------------------------------------------------
    def test_fallback_for_unknown_question(self):
        result = self.bot.get_answer("Where can I buy tickets for the Moon rocket flight?")
        self.assertTrue(result["is_fallback"])
        self.assertEqual(result["category"], "Unmatched")
        self.assertLess(result["confidence"], self.bot.threshold)
        self.assertGreater(len(result["suggestions"]), 0)

    def test_empty_query_fallback(self):
        result = self.bot.get_answer("   ")
        self.assertTrue(result["is_fallback"])
        self.assertIn("Please ask a question", result["answer"])

    # ----------------------------------------------------
    # 5. Flask Endpoints Integration Tests
    # ----------------------------------------------------
    def test_home_page_endpoint(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CampusConnect", response.data)
        self.assertIn(b"NLP Engine Active", response.data)

    def test_chat_api_successful_query(self):
        response = self.client.post(
            "/api/chat",
            data=json.dumps({"question": "When are the end-semester examinations conducted?"}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["category"], "Examinations")
        self.assertFalse(data["is_fallback"])
        self.assertGreater(data["confidence"], 0.20)

    def test_chat_api_fallback_query(self):
        response = self.client.post(
            "/api/chat",
            data=json.dumps({"question": "Quantum teleportation recipe"}),
            content_type="application/json"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertTrue(data["is_fallback"])
        self.assertIsInstance(data["suggestions"], list)

    def test_faqs_endpoint(self):
        response = self.client.get("/api/faqs")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreaterEqual(data["total"], 50)

    def test_categories_endpoint(self):
        response = self.client.get("/api/categories")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertGreaterEqual(len(data["categories"]), 5)

    def test_suggestions_endpoint(self):
        response = self.client.get("/api/suggestions?limit=5")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(len(data["suggestions"]), 5)

    def test_health_endpoint(self):
        response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["nlp_engine"], "online")


if __name__ == "__main__":
    unittest.main()
