# ---------------------------------
# MODULE 8 - CSAT PREDICTION MODEL
# ---------------------------------

"""
Customer Satisfaction (CSAT) Prediction Model.

Predicts post-resolution satisfaction score (0-1) for a ticket.
Enables agents to priorities tickets where satisfaction is at risk.

Algorithm: LightGBM Regressor (fast, handles tabular data well).
Target: continuous 0-1 (CSAT score)
"""

import logging
import numpy as np 
import pandas as pd 
from models.base_model import BaseMLModel
from feature_engineering.feature_builder import FeatureBuilder

logger = logging.getLogger(__name__)

class CSATModel(BaseMLModel):

    MODEL_TYPE = "regression"
    MODEL_VERSION = "1.0.0"

    def __init__(self, saved_models_dir: str = "./saved_models"):
        super().__init__("csat_model", saved_models_dir)

    def _build_model(self):
        try: 
            from lightbm import LGBMRegressor # pyright: ignore[reportMissingImports]
            return LGBMRegressor(
                n_estimators = 300,
                max_depth = 5, 
                learning_rate = 0.05,
                subsample = 0.8,
                random_state = 42,
                verbose = -1,
            )
        except ImportError:
            logger.warning("LightGBM not available - using GradientBoostingRegressor")
            from sklearn.ensemble import GradientBoostingClassifier
            return GradientBoostingClassifier(
                n_estimators = 200, 
                max_depth = 4, 
                learning_rate = 0.05,
                random_state = 42,
            )
        
    def _get_X_y(self, df: pd.DataFrame):
        cols = FeatureBuilder.csat_feature_names()
        avail = [c for c in cols if c in df.columns]
        X = df[avail].fillna(0)
        y = df["csat_score"].clip(0, 1)
        return X, y 
    
    def predict_from_ticket(self, ticket_data: dict) -> dict:
        features = FeatureBuilder.build_csat_features(ticket_data)
        return self.predict(features)
    
    def _build_prediction_output(self, X_scaled: np.ndarray, raw: dict) -> dict:
        score = float(self.model.predict(X_scaled)[0])
        score = max(0.0, min(1.0, score))

        if score >= 0.75: satisfaction = "HIGH"
        elif score >= 0.50: satisfaction = "MEDIUM"
        else: satisfaction = "LOW"

        return {
            "prediction_type": "csat",
            "score": round(score, 4),
            "risk_level": "LOW" if score >= 0.75 else "MEDIUM" if score >= 0.50 else "HIGH",
            "satisfaction_level": satisfaction,
            "top_reasons": self._csat_reasons(raw, score),
            "features_used": raw,
            "model_version": self.MODEL_VERSION,
            "stub": False,
        }
    
    @staticmethod
    def _csat_reasons(features: dict, score: float) -> list[str]:
        reasons = []
        if features.get("was_escalated", 0) == 1.0: reasons.append("Ticket was escalated - satisfaction risk")
        if features.get("resolution_time_hours", 0) > 48: reasons.append("Long resolution time impacts satisfaction")
        if features.get("agent_response_time_h", 0) > 4: reasons.append("Delayed agent response detected")
        if features.get("severity_enc", 0) >= 0.75: reasons.append("High severity increases dissatisfaction risk")
        if features.get("sentiment_score", 1) < 0.4: reasons.append("Initial negative sentiment recorded")
        return reasons[:4] or (["Good resolution signals - high satisfaction likely"] if score >= 0.7 else ["Moderate satisfaction signals"])
    
    def train_on_synthetic(self, n_samples: int = 500) -> dict:
        df = FeatureBuilder.generate_synthetic_training_data(n_samples, "csat")
        return self.train(df)

