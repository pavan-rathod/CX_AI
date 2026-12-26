import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from feature_engineering.feature_builder import FeatureBuilder
from models.churn.churn_model import ChurnModel
from models.escalation.escalation_model import EscalationModel 
from models.csat.csat_model import CSATModel
from models.resolution_time.resolution_time_model import ResolutionTimeModel 

TMPDIR = tempfile.mkdtemp()

def _train_churn():
    m = ChurnModel(TMPDIR)
    m.train_on_synthetic(200)
    return m 

def _train_escalation():
    m = EscalationModel(TMPDIR)
    m.train_on_synthetic(200)
    return m 

def test_churn_train_and_predict():
    m = _train_churn()
    assert m.is_trained_
    stats = {"avg_sentiment_score":0.2,"negative_feedback_count":7,
             "total_feedback_count":10,"escalation_count":3,
             "unresolved_ticket_count":2,"resolved_ticket_count":1,
             "avg_resolution_time_hours":60,"days_since_last_contact":25,
             "days_since_first_contact":90,"complaint_rate_7d":0.8,
             "complain_rate_30d":0.7,"avg_emotion_score":0.2,
             "critical_ticket_count":1,"csat_score":0.3}
    result = m.predict_from_stats(stats)
    assert "score" in result
    assert 0.0 <= result["score"] <= 1.0 
    assert result["risk_level"] in ["LOW","MEDIUM","HIGH"]
    assert isinstance(result["top_reasons"], list) 

def test_escalation_train_and_predict():
    m = _train_escalation()
    ticket = {"sentiment_label":"NEGATIVE","sentiment_score":0.1,
              "emotion":"anger","severity":"HIGH","department":"Payments",
              "word_count":50,"hour_of_day":22,"day_of_week":5,
              "is_after_hours":1,"agent_response_time_hours":6,
              "previous_escalation":1,"ticket_age_hours":12}
    result = m.predict_from_ticket(ticket)
    assert 0.0 <= result["score"] <= 1.0 
    assert result["prediction_type"] == "escalation"

def test_csat_train_and_predict():
    m = CSATModel(TMPDIR)
    m.train_on_synthetic(200)
    ticket = {"sentiment_score":0.3,"emotion":"frustration",
              "severity":"HIGH","resolution_time_hours":48,
              "agent_response_time_hours":4,"num_comments":3,
              "was_escalated":1,"resolution_length":200,
              "word_count":40,"previous_csat":0.4}
    result = m.predict_from_ticket(ticket)
    assert 0.0 <= result["score"] <= 1.0 
    assert "satisfaction_level" in result

def test_resolution_time_train_and_predict():
    m = ResolutionTimeModel(TMPDIR)
    m.train_on_synthetic(200)
    ticket = {"severity":"HIGH", "department":"Payments", "sentiment_score":0.2,
              "word_count":60, "hour_of_day":14, "day_of_week":2,
              "previous_escalations":1, "agent_workload":8, "has_unresolved_similar":1}
    result = m.predict_from_ticket(ticket)
    assert result["estimated_hours"] >= 1
    assert "timeline" in result

def test_save_and_load():
    ml = _train_churn()
    ml.save()
    m2 = ChurnModel(TMPDIR)
    loaded = m2.load()
    assert loaded
    assert m2.is_trained_
    stats = {"avg_sentiment_score":0.5,"negative_feedback_count":2,
             "total_feedback_count":5,"escalation_count":0,
             "unresolved_ticket_count":0,"resolved_ticket_count":4,
             "avg_resolution_time_hours":12,"days_since_last_contact":3,
             "days_since_first_contact":200,"complaint_rate_7d":0.1,
             "complaint_rate_30d":0.1,"avg_emotion_score":0.7,
             "critical_ticket_count":0,"csat_score":0.8}
    result = m2.predict_from_stats(stats)
    assert result["score"] is not None 



