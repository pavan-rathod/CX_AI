import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from predictors.predictor_registry import PredictorRegistry

TMPDIR = tempfile.mkdtemp()

USER_STATS = {
    "avg_sentiment_score":0.25,"negative_feedback_count":6,
    "total_feedback_count":8,"escalation_count":2,
    "unresolved_ticket_count":1,"resolved_ticket_count":2,
    "avg_resolution_time_hours":48,"days_since_last_contact":18,
    "days_since_first_contact":90,"complaint_rate_7d":0.6,
    "complaint_rate_30d":0.5,"avg_emotion_score":0.25,
    "critical_ticket_count":0,"csat_score":0.4,
}

TICKET_DATA = {
    "sentiment_score":0.2,"sentiment_label":"NEGATIVE",
    "emotion":"frustration","severity":"HIGH","department":"Payments",
    "word_count":45,"hour_of_day":15,"day_of_week":2,
    "agent_response_time_hours":3,"previous_escalations":1,
    "ticket_age_hours":6,"has_unresolved_similar":1,
    "resolution_time_hours":36,"num_comments":2,"was_escalated":0,
    "resolution_length":0,"previous_csat":0.5,"agent_workload":6,
}

def test_registry_initialize():
    reg = PredictorRegistry(TMPDIR)
    reg.initialize()
    status = reg.status()
    for name in ["churn","escalation","csat","resolution_time"]:
        assert status[name]["trained"], f"{name} not trained"

def test_predict_churn():
    reg = PredictorRegistry(TMPDIR)
    reg.initialize()
    result = reg.predict_churn(USER_STATS, explain=False)
    assert 0.0 <= result["score"] <= 1.0 
    assert result["risk_level"] in ["LOW","MEDIUM","HIGH"]

def test_predict_all():
    reg = PredictorRegistry(TMPDIR)
    reg.initialize()
    result = reg.predict_all(USER_STATS, TICKET_DATA)
    for key in ["churn","escalation","csat","resolution_time"]:
        assert key in result
        assert "score" in result[key]

def test_retrain():
    reg = PredictorRegistry(TMPDIR)
    reg.initialize()
    results = reg.retrain("churn")
    assert "churn" in results
    assert results["churn"]["status"] == "success"

    