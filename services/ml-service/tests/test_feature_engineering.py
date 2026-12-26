import sys, os 
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from feature_engineering.feature_builder import FeatureBuilder

def test_churn_features_keys():
    stats = {"avg_sentiment_score":0.3,"negative_feedback_count":5,
             "total_feedback_count":10,"escalation_count":2,
             "unresolved_ticket_count":1,"resolved_ticket_count":4,
             "avg_resolution_time_hours":30,"days_since_last_contact":20}
    feats = FeatureBuilder.build_churn_features(stats)
    for k in FeatureBuilder.churn_feature_names():
        assert k in feats, f"Missing churn features: {k}"

def test_escalation_features_keys():
    ticket = {"sentiment_label":"NEGATIVE","sentiment_score":0.2,
              "emotion":"anger","severity":"HIGH","department":"Payments"}
    feats = FeatureBuilder.build_escalation_features(ticket)
    for k in FeatureBuilder.escalation_feature_names():
        assert k in feats, f"Missing escalation feature: {k}"

def test_synthetic_churn_data():
    df = FeatureBuilder.generate_synthetic_training_data(100, "churn")
    assert len(df) == 100 
    assert "churned" in df.columns
    assert df["churned"].isin([0,1]).all()

def test_synthetic_escalation_data():
    df = FeatureBuilder.generate_synthetic_training_data(100, "escalation")
    assert "escalated" in df.columns 

def test_synthetic_csat_data():
    df = FeatureBuilder.generate_synthetic_training_data(100, "csat")
    assert "csat_score" in df.columns
    assert df["csat_score"].between(0,1).all()

def test_synthetic_resolution_data():
    df = FeatureBuilder.generate_synthetic_training_data(100, "resolution_time")
    assert "resolution_hours" in df.columns
    assert (df["resolution_hours"] > 0).all()



    
