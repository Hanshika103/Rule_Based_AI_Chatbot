"""
app.py — Flask Backend for Rule-Based AI Chatbot
Provides REST API endpoints consumed by the frontend.
"""

import os
import json
from pathlib import Path
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

from nlp_engine import ChatBot

# ---------------------------------------------------------------------------
# App Initialization
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).parent
INTENTS_PATH = BASE_DIR / "data" / "intents.json"

app = Flask(__name__)
CORS(app)

# Global chatbot instance (shared across requests in dev; use session-scoped in prod)
bot = ChatBot(INTENTS_PATH)


# ---------------------------------------------------------------------------
# Routes — UI
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the main chatbot UI."""
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------

@app.route("/api/chat", methods=["POST"])
def chat():
    """
    POST /api/chat
    Body: { "message": "user text" }
    Returns: { "response": "...", "tag": "...", "confidence": 0.0 }
    """
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    result = bot.respond(user_message)
    return jsonify(result)


@app.route("/api/history", methods=["GET"])
def history():
    """GET /api/history — Return conversation history."""
    return jsonify({"history": bot.get_history()})


@app.route("/api/history/clear", methods=["POST"])
def clear_history():
    """POST /api/history/clear — Clear conversation history."""
    bot.clear_history()
    return jsonify({"status": "Conversation cleared."})


@app.route("/api/intents", methods=["GET"])
def list_intents():
    """GET /api/intents — List all available intent tags."""
    return jsonify({"intents": bot.list_intents()})


@app.route("/api/intents/add", methods=["POST"])
def add_intent():
    """
    POST /api/intents/add
    Body: { "tag": "...", "patterns": [...], "responses": [...] }
    Adds a new intent dynamically without restarting.
    """
    data = request.get_json(silent=True) or {}
    tag = data.get("tag", "").strip()
    patterns = data.get("patterns", [])
    responses = data.get("responses", [])

    if not tag:
        return jsonify({"error": "Tag is required."}), 400
    if not patterns or not isinstance(patterns, list):
        return jsonify({"error": "At least one pattern is required."}), 400
    if not responses or not isinstance(responses, list):
        return jsonify({"error": "At least one response is required."}), 400

    try:
        bot.classifier.add_intent(tag, patterns, responses)
        bot.reload_intents()
        return jsonify({"status": f"Intent '{tag}' added successfully."})
    except ValueError as e:
        return jsonify({"error": str(e)}), 409


@app.route("/api/reload", methods=["POST"])
def reload_intents():
    """POST /api/reload — Hot-reload intents from JSON file."""
    bot.reload_intents()
    return jsonify({"status": "Intents reloaded successfully."})


@app.route("/api/health", methods=["GET"])
def health():
    """GET /api/health — Health check endpoint."""
    return jsonify({
        "status": "ok",
        "intents_count": len(bot.list_intents()),
        "history_length": len(bot.get_history())
    })


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("DEBUG", "true").lower() == "true"
    print(f"🤖 Rule-Based AI Chatbot running at http://127.0.0.1:{port}")
    app.run(host="0.0.0.0", port=port, debug=debug)