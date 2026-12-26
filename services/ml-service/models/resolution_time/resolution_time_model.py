# -------------------------------------------
# MODULE 8 - RESOLUTION TIME PREDICTION MODEL 
# -------------------------------------------

"""
Resolution Time Prediction Model.

Predicts how many hours a ticket will take to resolve.
Used by the Agent Copilot to set realistic customer expectations.

Algorithm: Random Forest Regressor with feature importance.
Target: continuous - resolution time in hours
"""

import logging
import numpy as np 
import pandas as pd 
from models.base_model import BaseMLModel
from feature_engineering.feature_builder import FeatureBuilder

logger = logging.getLogger(__name__)

class ResolutionTimeModel(BaseMLModel):

    MODEL_TYPE = "regression"
    MODEL_VERSION = "1.0.0"

    def __init__(self, saved_models_dir: str = "./saved_models"):
        super().__init__("resolution_time_model", saved_models_dir)

    def _build_model(self):
        from sklearn.ensemble import RandomForestRegressor
        return RandomForestRegressor(
            n_estimators = 200,
            max_depth = 8,
            random_state = 42,
            n_jobs = -1, 
        )
    
    def _get_X_y(self, df: pd.DataFrame):
        cols = FeatureBuilder.resolution_time_feature_names()
        avail = [c for c in cols if c in df.columns]
        X = df[avail].fillna(0)
        y = df["resolution_hours"].clip(1, 168)     # cap at 1 week 
        return X, y 
    
    def predict_from_ticket(self, ticket_data: dict) -> dict:
        features = FeatureBuilder.build_resolution_time_features(ticket_data)
        return self.predict(features)
    
    def _build_prediction_output(self, X_scaled: np.ndarray, raw: dict) -> dict:
        hours = float(self.model.predict(X_scaled)[0])
        hours = max(1.0, min(168.0, hours))

        if hours <= 4: timeline = "Within 4 hours"
        elif hours <= 24: timeline = "Withing 24 hours"
        elif hours <= 48: timeline = "1-2 business days"
        elif hours <= 72: timeline = "2-3 business days"
        else: timeline = f"Approximately {int(hours/24)} days"

        return {
            "prediction_type": "resolution_time",
            "score": round(hours / 168, 4),     # normalized 0-1
            "estimated_hours": round(hours, 1),
            "timeline": timeline,
            "risk_level": "HIGH" if hours > 48 else "MEDIUM" if hours > 12 else "LOW",
            "top_reasons": self._resolution_reasons(raw, hours),
            "features_used": raw,
            "model_version": self.MODEL_VERSION,
            "stub": False,
        }
    
    @staticmethod
    def _resolution_reasons(features: dict, hours: float) -> list[str]:
        reasons = []
        if features.get("severity_enc", 0) >= 0.75: reasons.append("High severity requires deeper investigation")
        if features.get("previous_escalation", 0) > 0: reasons.append("Prior escalations add handling complexity")
        if features.get("agent_workload", 0) > 7: reasons.append("Agent queue is currently high")
        if features.get("has_unresolved_similar", 0) == 1.0: reasons.append("Similar unresolved tickets exist - may delay")
        if features.get("department_enc", 0) >= 3: reasons.append("Department handling time is typically longer")
        return reasons[:4] or [f"Expected resolution: {int(hours)}h based on ticket profile"]
    
    def train_on_synthetic(self, n_samples: int = 500) -> dict:
        df = FeatureBuilder.generate_synthetic_training_data(n_samples, "resolution_time")
        return self.train(df)
