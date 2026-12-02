"""
Flask Application for College FAQ Chatbot Using NLP
Integrates NLTK, scikit-learn TF-IDF, and Cosine Similarity.
"""

from pathlib import Path
import logging
from flask import Flask, render_template, request, jsonify

from chatbot_engine import CollegeChatbot

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# Base directories
BASE_DIR = Path(__file__).resolve().parent

# Initialize Flask app
app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "templates"),
    static_folder=str(BASE_DIR / "static")
)

# Initialize NLP Chatbot Engine
try:
    bot = CollegeChatbot()
    logger.info("Chatbot Engine loaded successfully.")
except Exception as e:
    logger.error(f"Failed to load chatbot engine: {e}")
    bot = None


@app.route("/")
def index():
    """Serves the main interactive chatbot web interface."""
    categories = bot.get_categories() if bot else []
    stats = bot.get_stats() if bot else {}
    suggestions = bot.get_sample_suggestions(limit=6) if bot else []
    return render_template(
        "index.html",
        categories=categories,
        stats=stats,
        suggestions=suggestions
    )


@app.route("/api/chat", methods=["POST"])
def chat_endpoint():
    """
    NLP Chat endpoint.
    Receives user query, processes it via TF-IDF + Cosine Similarity,
    and returns answer, category, confidence, and contextual suggestions.
    """
    if not bot:
        return jsonify({
            "status": "error",
            "message": "Chatbot engine is currently unavailable."
        }), 503

    try:
        data = request.get_json(silent=True) or request.form or {}
        question = data.get("question", "").strip()

        if not question:
            return jsonify({
                "status": "warning",
                "answer": "Please ask a question! E.g. 'How can I apply for admission?' or 'What are the hostel rules?'",
                "category": "General",
                "matched_question": "",
                "confidence": 0.0,
                "confidence_percent": 0.0,
                "is_fallback": True,
                "suggestions": bot.get_sample_suggestions(limit=4)
            }), 200

        # Query NLP engine
        result = bot.get_answer(question)

        return jsonify({
            "status": "success",
            "query": question,
            "answer": result["answer"],
            "category": result["category"],
            "matched_question": result.get("matched_question", ""),
            "confidence": result["confidence"],
            "confidence_percent": result["confidence_percent"],
            "is_fallback": result["is_fallback"],
            "suggestions": result.get("suggestions", [])
        }), 200

    except Exception as e:
        logger.exception(f"Error handling chat request: {e}")
        return jsonify({
            "status": "error",
            "message": "An internal error occurred while processing your request.",
            "details": str(e)
        }), 500


@app.route("/api/faqs", methods=["GET"])
def get_faqs():
    """Returns FAQ items, optionally filtered by category query param."""
    if not bot:
        return jsonify({"status": "error", "message": "Engine unavailable"}), 503

    category = request.args.get("category", "").strip()
    faqs = bot.get_faqs_by_category(category if category else None)
    return jsonify({
        "status": "success",
        "total": len(faqs),
        "category": category or "All",
        "faqs": faqs
    })


@app.route("/api/categories", methods=["GET"])
def get_categories():
    """Returns list of all FAQ categories and their question counts."""
    if not bot:
        return jsonify({"status": "error", "message": "Engine unavailable"}), 503

    categories = bot.get_categories()
    return jsonify({
        "status": "success",
        "categories": categories
    })


@app.route("/api/suggestions", methods=["GET"])
def get_suggestions():
    """Returns curated starter suggestions for the user interface."""
    if not bot:
        return jsonify({"status": "error", "message": "Engine unavailable"}), 503

    limit = request.args.get("limit", default=6, type=int)
    suggestions = bot.get_sample_suggestions(limit=limit)
    return jsonify({
        "status": "success",
        "suggestions": suggestions
    })


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint with statistics."""
    if not bot:
        return jsonify({"status": "degraded", "nlp_engine": "offline"}), 500

    stats = bot.get_stats()
    return jsonify({
        "status": "healthy",
        "nlp_engine": "online",
        "total_faqs": stats["total_faqs"],
        "total_categories": stats["total_categories"],
        "similarity_threshold": stats["threshold"]
    })


if __name__ == "__main__":
    # Run development server
    port = 5000
    print(f"\n* Starting CampusConnect NLP FAQ Chatbot on http://127.0.0.1:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=False)
