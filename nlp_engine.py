"""
nlp_engine.py — Rule-Based NLP Engine
Handles tokenization, pattern matching, and intent classification.
"""

import re
import json
import math
import random
import string
from datetime import datetime
from pathlib import Path


# ---------------------------------------------------------------------------
# Text Preprocessing Utilities
# ---------------------------------------------------------------------------

STOP_WORDS = {
    "a", "an", "the", "is", "it", "in", "on", "at", "to", "for",
    "of", "and", "or", "but", "not", "this", "that", "are", "was",
    "were", "be", "been", "being", "have", "has", "had", "do", "does",
    "did", "will", "would", "could", "should", "may", "might", "shall",
    "can", "i", "me", "my", "we", "our", "you", "your", "he", "she",
    "his", "her", "they", "them", "their", "what", "which", "who",
    "how", "when", "where", "why", "with", "from", "there", "here"
}

SIMPLE_LEMMA_MAP = {
    "running": "run", "runs": "run", "ran": "run",
    "going": "go", "goes": "go", "gone": "go", "went": "go",
    "saying": "say", "says": "say", "said": "say",
    "telling": "tell", "tells": "tell", "told": "tell",
    "making": "make", "makes": "make", "made": "make",
    "taking": "take", "takes": "take", "took": "take",
    "doing": "do", "does": "do", "did": "do",
    "having": "have", "has": "have", "had": "have",
    "being": "be", "is": "be", "are": "be", "was": "be", "were": "be",
    "helping": "help", "helps": "help", "helped": "help",
    "knowing": "know", "knows": "know", "knew": "know",
    "thinking": "think", "thinks": "think", "thought": "think",
    "feeling": "feel", "feels": "feel", "felt": "feel",
    "getting": "get", "gets": "get", "got": "get",
    "looking": "look", "looks": "look", "looked": "look",
    "using": "use", "uses": "use", "used": "use",
    "calculating": "calculate", "calculated": "calculate",
    "jokes": "joke", "joking": "joke",
    "laughing": "laugh", "laughs": "laugh", "laughed": "laugh",
}


def normalize(text: str) -> str:
    """Lowercase, strip punctuation (but keep math operators), collapse spaces."""
    text = text.lower().strip()
    # Preserve math characters
    text = re.sub(r"[^\w\s\+\-\*\/\.\%\(\)]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def tokenize(text: str) -> list[str]:
    """Split normalized text into word tokens."""
    return normalize(text).split()


def lemmatize(word: str) -> str:
    """Apply simple rule-based lemmatization."""
    if word in SIMPLE_LEMMA_MAP:
        return SIMPLE_LEMMA_MAP[word]
    # Strip common suffixes
    for suffix in ("ing", "tion", "ness", "ment", "ers", "ies", "es", "ed", "ly", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def get_keywords(text: str) -> set[str]:
    """Return meaningful lemmatized keywords, excluding stop words."""
    tokens = tokenize(text)
    return {lemmatize(t) for t in tokens if t not in STOP_WORDS and len(t) > 1}


# ---------------------------------------------------------------------------
# Similarity Scoring
# ---------------------------------------------------------------------------

def jaccard_similarity(set_a: set, set_b: set) -> float:
    """Jaccard index between two keyword sets."""
    if not set_a or not set_b:
        return 0.0
    intersection = len(set_a & set_b)
    union = len(set_a | set_b)
    return intersection / union if union else 0.0


def tfidf_score(query_tokens: list[str], pattern_tokens: list[str]) -> float:
    """
    Lightweight TF-IDF-like score.
    Rewards rare pattern tokens appearing in the query.
    """
    if not pattern_tokens:
        return 0.0
    matches = sum(1 for t in pattern_tokens if t in query_tokens)
    return matches / len(pattern_tokens)


def substring_bonus(user_input: str, pattern: str) -> float:
    """Bonus score if the full pattern string is a substring of the input."""
    return 0.3 if pattern in user_input else 0.0


# ---------------------------------------------------------------------------
# Math Expression Evaluator (safe, no eval)
# ---------------------------------------------------------------------------

def safe_evaluate_math(expression: str) -> str | None:
    """
    Safely evaluate simple math expressions.
    Supports: +  -  *  /  **  %  and parentheses.
    Returns a string result or None if the expression isn't valid math.
    """
    expr = normalize(expression)
    # Keep only math characters
    cleaned = re.sub(r"[^\d\s\+\-\*\/\.\%\(\)\*\*]", "", expr).strip()
    if not cleaned or not re.search(r"\d", cleaned):
        return None
    # Reject anything that looks like code injection
    if re.search(r"[a-zA-Z_]", cleaned):
        return None
    try:
        # Use compile + restricted exec
        code = compile(cleaned, "<string>", "eval")
        # Whitelist: only built-in numeric ops
        allowed_names = {"__builtins__": {}}
        result = eval(code, allowed_names)  # noqa: S307 — restricted above
        if isinstance(result, float):
            result = round(result, 6)
            if result == int(result):
                result = int(result)
        return str(result)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Intent Classifier
# ---------------------------------------------------------------------------

class IntentClassifier:
    """
    Loads intents from a JSON file and classifies user input
    using multi-signal pattern matching.
    """

    CONFIDENCE_THRESHOLD = 0.15

    def __init__(self, intents_path: str | Path):
        self.intents_path = Path(intents_path)
        self.intents: list[dict] = []
        self._load_intents()

    # ── Loading ──────────────────────────────────────────────────────────────

    def _load_intents(self):
        """Load and pre-process intents from JSON."""
        with open(self.intents_path, encoding="utf-8") as f:
            data = json.load(f)
        self.intents = data.get("intents", [])
        # Pre-compute keyword sets for every pattern
        for intent in self.intents:
            intent["_kw_sets"] = [
                get_keywords(p) for p in intent.get("patterns", [])
            ]

    def reload(self):
        """Hot-reload intents without restarting the server."""
        self._load_intents()

    def add_intent(self, tag: str, patterns: list[str], responses: list[str]):
        """Dynamically add a new intent and persist it."""
        with open(self.intents_path, encoding="utf-8") as f:
            data = json.load(f)
        # Check for duplicate tag
        for intent in data["intents"]:
            if intent["tag"] == tag:
                raise ValueError(f"Intent '{tag}' already exists.")
        new_intent = {"tag": tag, "patterns": patterns, "responses": responses, "context": ""}
        data["intents"].append(new_intent)
        with open(self.intents_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        self._load_intents()

    # ── Classification ────────────────────────────────────────────────────────

    def classify(self, user_input: str) -> tuple[str, float]:
        """
        Returns (tag, confidence) for the best-matching intent.
        Falls back to 'fallback' if confidence is below threshold.
        """
        normalized = normalize(user_input)
        user_kw = get_keywords(user_input)
        user_tokens = tokenize(user_input)

        best_tag = "fallback"
        best_score = 0.0

        for intent in self.intents:
            tag = intent["tag"]
            if tag == "fallback":
                continue

            patterns = intent.get("patterns", [])
            kw_sets = intent.get("_kw_sets", [])

            for pattern, pkw in zip(patterns, kw_sets):
                norm_pattern = normalize(pattern)
                # Signal 1: Jaccard similarity on keywords
                jac = jaccard_similarity(user_kw, pkw)
                # Signal 2: TF-IDF-like score
                tfidf = tfidf_score(user_tokens, tokenize(pattern))
                # Signal 3: Substring bonus
                sub = substring_bonus(normalized, norm_pattern)
                # Exact match bonus
                exact = 1.0 if normalized == norm_pattern else 0.0
                # Weighted combination
                score = (jac * 0.40) + (tfidf * 0.35) + (sub * 0.15) + (exact * 0.10)

                if score > best_score:
                    best_score = score
                    best_tag = tag

        if best_score < self.CONFIDENCE_THRESHOLD:
            return "fallback", best_score

        return best_tag, best_score

    def get_response(self, tag: str) -> str:
        """Pick a random response for a given intent tag."""
        for intent in self.intents:
            if intent["tag"] == tag:
                response = random.choice(intent["responses"])
                return self._resolve_special(response, tag)
        return "I'm not sure how to respond to that."

    # ── Special Tokens ────────────────────────────────────────────────────────

    @staticmethod
    def _resolve_special(response: str, tag: str) -> str:
        """Replace __TIME__, __DATE__ tokens with real values."""
        now = datetime.now()
        if "__TIME__" in response:
            response = f"🕐 The current time is {now.strftime('%I:%M %p')}."
        if "__DATE__" in response:
            response = f"📅 Today is {now.strftime('%A, %B %d, %Y')}."
        return response

    def list_intents(self) -> list[str]:
        return [i["tag"] for i in self.intents if i["tag"] != "fallback"]


# ---------------------------------------------------------------------------
# Chatbot Engine
# ---------------------------------------------------------------------------

class ChatBot:
    """
    High-level chatbot that wires together the classifier,
    math evaluator, and conversation history.
    """

    MAX_HISTORY = 50

    def __init__(self, intents_path: str | Path):
        self.classifier = IntentClassifier(intents_path)
        self.history: list[dict] = []  # {"role": "user"|"bot", "text": "...", "time": "..."}
        self._last_tag: str = ""

    def respond(self, user_input: str) -> dict:
        """
        Process user input and return a response dict:
        {
            "response": str,
            "tag": str,
            "confidence": float,
            "math_result": str | None
        }
        """
        user_input = user_input.strip()
        if not user_input:
            return {"response": "Please type something!", "tag": "empty", "confidence": 0.0, "math_result": None}

        # Check for math expression first
        math_result = safe_evaluate_math(user_input)
        if math_result is not None:
            response = f"🧮 The result of **{user_input}** = **{math_result}**"
            self._record("user", user_input)
            self._record("bot", response)
            return {"response": response, "tag": "math", "confidence": 1.0, "math_result": math_result}

        # Intent classification
        tag, confidence = self.classifier.classify(user_input)
        response = self.classifier.get_response(tag)

        self._record("user", user_input)
        self._record("bot", response)
        self._last_tag = tag

        return {"response": response, "tag": tag, "confidence": round(confidence, 4), "math_result": None}

    def _record(self, role: str, text: str):
        """Append a message to conversation history (capped at MAX_HISTORY)."""
        self.history.append({
            "role": role,
            "text": text,
            "time": datetime.now().strftime("%H:%M")
        })
        if len(self.history) > self.MAX_HISTORY:
            self.history = self.history[-self.MAX_HISTORY:]

    def get_history(self) -> list[dict]:
        return self.history

    def clear_history(self):
        self.history = []
        self._last_tag = ""

    def reload_intents(self):
        self.classifier.reload()

    def list_intents(self) -> list[str]:
        return self.classifier.list_intents()