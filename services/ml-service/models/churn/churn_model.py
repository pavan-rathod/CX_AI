# ---------------------------------
# MODULE 8 - CHURN PREDICTION MODEL
# ---------------------------------

"""
Churn Prediction Model.

Algorithm: Gradient Boosting (XGBoost primary, sklearn GBM fallback).
Target: binary - will the user churn? (1 = churn, 0 = retain)

Threshold guidance:
    score >= 0.70 -> HIGH risk - immediate retention action 
    score >= 0.40 -> MEDIUM risk - proactive outreach
    score < 0.40 -> LOW risk - monitor
"""

import logging
import numpy as np 
import pandas as pd 
from models.base_model import BaseMLModel
from feature_engineering.feature_builder import FeatureBuilder 

logger = logging.getLogger(__name__)

class ChurnModel(BaseMLModel):
    MODEL_TYPE = "classification"
    MODEL_VERSION = "1.0.0"

    def __init__(self, saved_models_dir: str = "./saved_models"):
        super().__init__("churn_model", saved_models_dir)
        self._feature_builder = FeatureBuilder()

    # --- Build model -------------
    def _build_model(self):
        try:
            from xgboost import XGBClassifer # pyright: ignore[reportMissingImports]
            return XGBClassifer(
                n_estimators = 300,
                max_depth = 5, 
                learning_rate = 0.05,
                subsample = 0.8,
                colsample_bytree = 0.8,
                scale_pos_weight = 2,       # handle class imbalance
                use_label_encoder = False,
                eval_metric = "logloss",
                random_state = 42, 
            )
        except ImportError:
            logger.warning("XGBoost not available - using GradientBoostingClassifer")
            from sklearn.ensemble import GradientBoostingClassifier
            return GradientBoostingClassifier(
                n_estimators = 200,
                max_depth = 4,
                learning_rate = 0.05,
                subsample = 0.8,
                random_state = 42, 
            )
        
    # --- Data extraction ---------
    def _get_X_y(self, df: pd.DataFrame):
        feature_cols = FeatureBuilder.churn_feature_names()
        available = [c for c in feature_cols if c in df.columns]
        X = df[available].fillna(0)
        y = df["churned"].astype(int)
        return X, y 
    
    # --- Predict -----------------
    def predict_from_stats(self, user_stats: dict) -> dict: 
        """High-level API: accepts raw user stats dict -> returns prediction."""
        features = FeatureBuilder.build_churn_features(user_stats)
        return self.predict(features)
    
    def _build_prediction_output(self, X_scaled: np.ndarray, raw: dict) -> dict: 
        proba = float(self.model.predict_proba(X_scaled)[0][1])
        risk = self.risk_level(proba)
        top_reasons = self._get_top_reasons(raw, proba)

        return {
            "prediction_type": "churn",
            "score": round(proba, 4),
            "risk_level": risk,
            "top_reasons": top_reasons,
            "features_used": raw,
            "model_version": self.MODEL_VERSION,
            "stub": False,
        }
    
    @staticmethod
    def _get_top_reasons(features: dict, score: float) -> list[str]:
        """Rule-based reason extraction from feature values (pre-SHAP)."""
        reasons = []
        if features.get("neg_feedback_rate", 0) > 0.5: reasons.append("High negative feedback rate")
        if features.get("escalation_count", 0) > 2: reasons.append("Multiple escalation recorder")
        if features.get("unresolved_ticket_count", 0) > 1: reasons.append("Unresolved tickets pending")
        if features.get("days_since_last_contact", 0) > 20: reasons.append("Extended inactivity detected")
        if features.get("avg_resolution_time_h", 0) > 48: reasons.append("Poor resolution time history")
        if features.get("complaint_rate_30d", 0) > 0.5: reasons.append("High complaint rate last 30 days")
        if features.get("csat_score", 1) < 0.4: reasons.append("Low satisfaction score")
        if not reasons:
            if score >= 0.5:
                reasons.append("Combined signal pattern indicates elevated churn risk")
            else:
                reasons.append("No significant churn signals detected")
        return reasons[:5]
    
    # --- Train on synthetic data ----
    def train_on_synthetic(self, n_samples: int = 500) -> dict:
        """Bootstrap training when no real data is available."""
        df = FeatureBuilder.generate_synthetic_training_data(n_samples, "churn")
        return self.train(df)
    
    

