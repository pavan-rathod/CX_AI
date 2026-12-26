# --------------------------------
# TESTS 
# --------------------------------
"""Unit tests for SentimentEngine - run with GPU/internet using stub mode."""
import sys, os 
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from models.sentiment.sentiment_engine import SentimentEngine

def test_negative_text():
    engine = SentimentEngine()
    result = engine.analyze("Payment failed and money was deducted. Worst experience")
    assert result["sentiment_label"] == "NEGATIVE"
    assert 0.0 <= result["sentiment_score"] <= 1.0 
    assert result["confidence"] > 0 

def test_positive_text():
    engine = SentimentEngine()
    result = engine.analyze("Amazing service! Everything was smooth and fast.")
    assert result["sentiment_label"] == "POSITIVE"

def test_empty_text():
    engine = SentimentEngine()
    result = engine.analyze("")
    assert result["sentiment_label"] == "NEUTRAL"

def test_batch():
    engine = SentimentEngine()
    texts = ["Great!", "Terrible service", "It was okay"]
    results = engine.batch_analyze(texts)
    assert len(results) == 3 
    assert all("sentiment_label" in r for r in results)

def test_result_schema():
    engine = SentimentEngine()
    result = engine.analyze("The product is broken and support is terrible.")
    required_keys = ["sentiment_label","sentiment_score","confidence","all_scores","model_used","stub"]
    for k in required_keys:
        assert k in result, f"Missing key: {k}"

