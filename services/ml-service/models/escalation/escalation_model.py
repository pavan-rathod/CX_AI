# --------------------------------------
# MODULE 8 - ESCALATION PREDICTION MODEL
# -------------------------------------- 

"""
Escalation Prediction Model.

Predicts whether a ticket will be escalated before it is actually escalated.
Enables proactive intervention by team leaders.

Algorithm: Random Forest + Logistic Regression ensemble (voting).
Target: binary - will ticket be escalated? (1 = yes, 0 = no)
"""

import logging 
import numpy as np 
import pandas as pd 
from models.base_model import BaseMLModel 
from feature_engineering.feature_builder import FeatureBuilder

logger = logging.getLogger(__name__)

class EscalationModel(BaseMLModel):

    MODEL_TYPE = "classification"
    MODEL_VERSION = "1.0.0"

    def __init__(self, saved_models_dir: str = "./saved_models"):
        super().__init__("escalation_model", saved_models_dir)

    def _build_model(self):
        from sklearn.ensemble import VotingClassifier, RandomForestClassifier 
        from sklearn.linear_model import LogisticRegression 

        rf = RandomForestClassifier(
            n_estimators = 200,
            max_depth = 6,
            class_weight = "balanced",
            random_state = 42,
            n_jobs = -1,
        )
        lr = LogisticRegression(
            class_weight = "balanced",
            max_iter = 500, 
            random_state = 42,
        )
        return VotingClassifier(
            estimators = [("rf", rf), ("lr", lr)],
            voting = "soft",
        )
    
    def _get_X_y(self, df: pd.DataFrame):
        cols = FeatureBuilder.escalation_feature_names()
        avail = [c for c in cols if c in df.columns]
        X = df[avail].fillna(0)
        y = df["escalated"].astype(int)
        return X, y 
    
    def predict_from_ticket(self, ticket_data: dict) -> dict: 
        features = FeatureBuilder.build_escalation_features(ticket_data)
        return self.predict(features)
    
    def _build_prediction_output(self, X_scaled: np.ndarray, raw: dict) -> dict:
        proba = float(self.model.predict_proba(X_scaled)[0][1])
        risk = self.risk_level(proba)
        reasons = self._escalation_reasons(raw, proba)
        return {
            "prediction_type": "escalation",
            "score": round(proba, 4),
            "risk_level": risk,
            "top_reasons": reasons,
            "features_used": raw,
            "model_version": self.MODEL_VERSION,
            "stub": False,
        }
    
    @staticmethod
    def _escalation_reasons(features: dict, score: float) -> list[str]:
        reasons = []
        if features.get("severity_enc", 0) >= 0.75: reasons.append("HIGH or CRITICAL severity ticket")
        if features.get("previous_escalations", 0) > 0: reasons.append("Customer has prior escalation history")
        if features.get("sentiment_enc", 0.5) <= 0.0: reasons.append("Extreme negative sentiment detected")
        if features.get("agent_response_time_h", 0) > 4: reasons.append("Slow agent response time")
        if features.get("is_after_hours", 0) == 1.0: reasons.append("Ticket submitted outside business hours")
        if features.get("has_unresolved_similar", 0) == 1.0: reasons.append("Similar unresolved tickets exist")
        return reasons[:4] or ["Combined ticket signals suggest escalation risk"]
    
    def train_on_synthetic(self, n_samples: int = 500) -> dict:
        df = FeatureBuilder.generate_synthetic_training_data(n_samples, "escalation")
        return self.train(df)
    
    
