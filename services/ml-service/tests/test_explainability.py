import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from models.churn.churn_model import ChurnModel
from explainability.explainer import ExplainabilityEngine
from feature_engineering.feature_builder import FeatureBuilder

TMPDIR = tempfile.mkdtemp()

SAMPLE_STATS = {
    "avg_sentiment_score":0.2, "negative_feedback_count":8,
    "total_feedback_count":10, "escalation_count":3,
    "unresolved_ticket_count":2, "resolved_ticket_count":1,
    "avg_resolution_time_hours":72, "days_since_last_contact":25,
    "days_since_first_contact":120, "complaint_rate_7d":0.8,
    "complaint_rate_30d":0.6, "avg_emotion_score":0.2,
    "critical_ticket_count":1, "csat_score":0.3,
}

def _trained_model():
    m = ChurnModel(TMPDIR)
    m.train_on_synthetic(200)
    return m 

def test_rule_based_explain():
    m = _trained_model()
    engine = ExplainabilityEngine()
    feats = FeatureBuilder.build_churn_features(SAMPLE_STATS)
    result = engine._rule_based_explain(m, feats)
    assert "feature_importance" in result
    assert "top_drivers" in result
    assert "summary" in result
    assert isinstance(result["feature_importance"], list)

def test_explain_schema():
    m = _trained_model()
    engine = ExplainabilityEngine()
    feats = FeatureBuilder.build_churn_features(SAMPLE_STATS)
    result = engine.explain(m, feats, method="auto")
    required = ["method","feature_importance","top_drivers","summary","what_if"]
    for k in required:
        assert k in result, f"Missing key: {k}"

def test_explain_untrained_model():
    m = ChurnModel(TMPDIR + "/untrained")
    engine = ExplainabilityEngine()
    feats = FeatureBuilder.build_churn_features(SAMPLE_STATS)
    result = engine.explain(m,  feats)
    assert result["method"] == "none"

    