"""
tests/test_chatbot.py — Unit Tests for Rule-Based AI Chatbot
Run with: pytest tests/ -v
"""

import sys
import json
import pytest
from pathlib import Path

# Ensure project root is importable
sys.path.insert(0, str(Path(__file__).parent.parent))

from nlp_engine import (
    normalize, tokenize, lemmatize, get_keywords,
    jaccard_similarity, safe_evaluate_math,
    IntentClassifier, ChatBot
)

INTENTS_PATH = Path(__file__).parent.parent / "data" / "intents.json"


# ─── Text Processing Tests ─────────────────────────────────────────────────────

class TestTextProcessing:

    def test_normalize_lowercase(self):
        assert normalize("Hello World!") == "hello world "

    def test_normalize_strips_punctuation(self):
        result = normalize("What's up, buddy?")
        assert "?" not in result
        assert "'" not in result

    def test_normalize_preserves_math(self):
        result = normalize("5 + 3 * 2")
        assert "+" in result
        assert "*" in result

    def test_tokenize_returns_list(self):
        tokens = tokenize("Hello World")
        assert isinstance(tokens, list)
        assert "hello" in tokens
        assert "world" in tokens

    def test_lemmatize_known_word(self):
        assert lemmatize("running") == "run"
        assert lemmatize("jokes") == "joke"

    def test_lemmatize_unknown_word(self):
        # Unknown words returned as-is if no suffix match
        result = lemmatize("cat")
        assert isinstance(result, str)

    def test_get_keywords_filters_stopwords(self):
        kw = get_keywords("what is the weather today")
        assert "what" not in kw
        assert "is" not in kw
        assert "the" not in kw
        # "weather" or its lemma should remain
        assert any("weather" in k for k in kw)


# ─── Similarity Tests ─────────────────────────────────────────────────────────

class TestSimilarity:

    def test_jaccard_identical_sets(self):
        s = {"hello", "world"}
        assert jaccard_similarity(s, s) == 1.0

    def test_jaccard_disjoint_sets(self):
        a = {"hello"}
        b = {"world"}
        assert jaccard_similarity(a, b) == 0.0

    def test_jaccard_partial_overlap(self):
        a = {"a", "b", "c"}
        b = {"b", "c", "d"}
        score = jaccard_similarity(a, b)
        assert 0 < score < 1

    def test_jaccard_empty_sets(self):
        assert jaccard_similarity(set(), {"hello"}) == 0.0


# ─── Math Evaluator Tests ─────────────────────────────────────────────────────

class TestMathEvaluator:

    def test_simple_addition(self):
        assert safe_evaluate_math("2 + 3") == "5"

    def test_multiplication(self):
        assert safe_evaluate_math("6 * 7") == "42"

    def test_division(self):
        assert safe_evaluate_math("10 / 4") == "2.5"

    def test_complex_expression(self):
        assert safe_evaluate_math("(2 + 3) * 4") == "20"

    def test_modulo(self):
        assert safe_evaluate_math("17 % 5") == "2"

    def test_power(self):
        assert safe_evaluate_math("2 ** 8") == "256"

    def test_non_math_returns_none(self):
        assert safe_evaluate_math("hello world") is None

    def test_empty_returns_none(self):
        assert safe_evaluate_math("") is None

    def test_code_injection_rejected(self):
        # Should return None, not execute
        assert safe_evaluate_math("__import__('os').system('ls')") is None


# ─── Intent Classifier Tests ──────────────────────────────────────────────────

class TestIntentClassifier:

    @pytest.fixture
    def classifier(self):
        return IntentClassifier(INTENTS_PATH)

    def test_loads_intents(self, classifier):
        assert len(classifier.intents) > 0

    def test_greeting_classified(self, classifier):
        tag, conf = classifier.classify("hello")
        assert tag == "greeting"
        assert conf > 0

    def test_goodbye_classified(self, classifier):
        tag, conf = classifier.classify("goodbye")
        assert tag == "goodbye"

    def test_joke_classified(self, classifier):
        tag, conf = classifier.classify("tell me a joke")
        assert tag == "joke"

    def test_thanks_classified(self, classifier):
        tag, conf = classifier.classify("thank you")
        assert tag == "thanks"

    def test_fallback_for_unknown(self, classifier):
        tag, conf = classifier.classify("xyzzy nonsense gobbledygook 1234")
        assert tag == "fallback"

    def test_get_response_returns_string(self, classifier):
        resp = classifier.get_response("greeting")
        assert isinstance(resp, str)
        assert len(resp) > 0

    def test_time_response_resolved(self, classifier):
        resp = classifier.get_response("time")
        # Should not contain raw token
        assert "__TIME__" not in resp

    def test_date_response_resolved(self, classifier):
        resp = classifier.get_response("date")
        assert "__DATE__" not in resp

    def test_list_intents(self, classifier):
        intents = classifier.list_intents()
        assert isinstance(intents, list)
        assert "greeting" in intents
        assert "fallback" not in intents  # fallback excluded


# ─── ChatBot Engine Tests ─────────────────────────────────────────────────────

class TestChatBot:

    @pytest.fixture
    def bot(self):
        return ChatBot(INTENTS_PATH)

    def test_respond_returns_dict(self, bot):
        result = bot.respond("hello")
        assert "response" in result
        assert "tag" in result
        assert "confidence" in result

    def test_respond_empty_input(self, bot):
        result = bot.respond("")
        assert "response" in result

    def test_history_recorded(self, bot):
        bot.respond("hi there")
        history = bot.get_history()
        assert len(history) >= 2  # user + bot
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "bot"

    def test_clear_history(self, bot):
        bot.respond("hello")
        bot.clear_history()
        assert bot.get_history() == []

    def test_math_expression(self, bot):
        result = bot.respond("15 + 25")
        assert result["tag"] == "math"
        assert result["math_result"] == "40"

    def test_multiple_turns(self, bot):
        bot.respond("hello")
        bot.respond("tell me a joke")
        bot.respond("thank you")
        assert len(bot.get_history()) == 6  # 3 user + 3 bot

    def test_list_intents(self, bot):
        intents = bot.list_intents()
        assert len(intents) > 0


# ─── Integration Test ─────────────────────────────────────────────────────────

class TestIntegration:
    """End-to-end conversation flow tests."""

    @pytest.fixture
    def bot(self):
        return ChatBot(INTENTS_PATH)

    def test_full_conversation(self, bot):
        exchanges = [
            ("hello", "greeting"),
            ("tell me a joke", "joke"),
            ("what time is it", "time"),
            ("25 * 4", "math"),
            ("thank you", "thanks"),
            ("goodbye", "goodbye"),
        ]
        for user_msg, expected_tag in exchanges:
            result = bot.respond(user_msg)
            assert result["tag"] == expected_tag, \
                f"Input '{user_msg}' → expected tag '{expected_tag}', got '{result['tag']}'"

    def test_case_insensitive(self, bot):
        r1 = bot.respond("HELLO")
        r2 = bot.respond("hello")
        assert r1["tag"] == r2["tag"] == "greeting"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])