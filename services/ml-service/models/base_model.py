"""
BaseMLModel - shared interface for all four predictive models.

Every model expose:
    train(df) -> metrics dict 
    predict(features) -> prediction dict 
    save(path) -> persists model + scaler + metadata
    load(path) -> restores from disk 
    evaluate(df) -> full evaluation report
"""

import os 
import json 
import logging
import joblib
import numpy as np
import pandas as pd 
from datetime import datetime, timezone
from abc import ABC, abstractmethod
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, mean_absolute_error, r2_score,
    classification_report, confusion_matrix,
)

logger = logging.getLogger(__name__)

class BaseMLModel(ABC):

    MODEL_TYPE = "base"     # override in subclass: "classification" | "regression"
    MODEL_VERSION = "1.0.0"

    def __init__(self, model_name: str, saved_models_dir: str = "./saved_models"):
        self.model_name = model_name
        self.saved_modesl_dir = saved_models_dir
        self.model = None 
        self.scaler = StandardScaler()
        self.feature_names_ = []
        self.is_trained_ = False
        self.train_metrics_ = {}
        self.trained_at_ = None 

    # --- Abstract interface -------
    @abstractmethod
    def _build_model(self):
        """Return an untrained sklearn/XGBoost/LightGBM model instance."""

    @abstractmethod
    def _get_X_y(self, df: pd.DataFrame):
        """Extract feature matrix X and target y from DataFrame."""

    @abstractmethod
    def _build_prediction_output(self, X_scaled: np.ndarray, raw: dict) -> dict: 
        """Build the final prediction dict from model output."""

    # --- Train -------------------
    def train(self, df: pd.DataFrame) -> dict:
        if len(df) < 10:
            raise ValueError(f"Need at least 10 samples to train {self.model_name}")
        
        X, y = self._get_X_y(df)
        self.feature_names_ = list(X.columns) if hasattr(X, "columns") else []

        X_arr = X.values if hasattr(X, "values") else np.array(X)
        X_scaled = self.scaler.fit_transform(X_arr)

        X_tr, X_te, y_tr, y_te = self.train_test_split(
            X_scaled, y, test_size=0.2, random_state=42
        )

        if self.model is None:
            self.model = self._build_model()

        self.model.fit(X_tr, y_tr)
        self.is_trained_ = True 
        self.trained_at_ = datetime.now(timezone.utc).isoformat()

        metrics = self._compute_metrics(X_te, y_te)
        self.train_metrics_ = metrics

        logger.info("Trained %s | samples=%d | metrics=%s", self.model_name, len(df), metrics)
        return metrics
    
    # --- Predict ------------------
    def predict(self, features: dict) -> dict: 
        if not self.is_trained_:
            logger.warning("%s not trained - loading or using stub", self.model_name)
            self._try_load()
        if not self.is_trained_:
            return self._stub_prediction(features) 
        
        try:
            X_arr = self._features_to_array(features)
            X_scaled = self.scaler.transform(X_arr)
            return self._build_prediction_output(X_scaled, features)
        except Exception as exc:
            logger.error("Prediction failed for %s: %s", self.model_name, exc)
            return self._stub_prediction(features)
        
    # --- Save / Load -------------
    def save(self, path: str = None):
        path = path or os.path.join(self.saved_modesl_dir, self.model_name)
        os.makedirs(path, exist_ok=True)
        joblib.dump(self.model, os.path.join(path, "model.pkl"))
        joblib.dump(self.scaler, os.path.join(path, "scaler.pkl"))
        meta = {
            "model_name": self.model_name,
            "model_version": self.MODEL_VERSION,
            "feature_names": self.feature_names_,
            "train_metrics": self.train_metrics_,
            "trained_at": self.trained_at_,
            "model_type": self.MODEL_TYPE,
        }
        with open(os.path.join(path, "metadata.json"), "w") as f:
            json.dump(meta, f, indent=2)
        logger.info("Model saved to %s", path)

    def load(self, path: str = None):
        path = path or os.path.join(self.saved_modesl_dir, self.model_name)
        model_path = os.path.join(path, "model.pkl")
        if not os.path.exists(self.model_path):
            logger.warning("No saved model at %s", path)
            return False 
        
        try:
            self.model = joblib.load(model_path)
            self.scaler = joblib.load(os.path.join(path, "scaler.pkl"))
            with open(os.path.join(path, "metadata.json")) as f:
                meta = json.load(f)
            self.feature_names_ = meta.get("feature_names", [])
            self.train_metrics_ = meta.get("train_metrics", {})
            self.trained_at_ = meta.get("trained_at")
            self.is_trained_ = True
            logger.info("Model loaded from %s | trained_at=%s, path, self.trained_at_")
            return True
        except Exception as exc:
            logger.error("Failed to load model from %s: %s", path, exc)
            return False
        
    def _try_load(self):
        self.load()

    # --- Evaluate ----------------
    def evaluate(self, df: pd.DataFrame) -> dict:
        if not self.is_trained_:
            return {"error": "Model not trained"}
        X, y = self._get_X_y(df)
        X_arr = X.values if hasattr(X, "values") else np.array(X)
        X_scaled = self.scaler.transform(X_arr)
        return self._compute_metrics(X_scaled, y)
    
    # --- Internal helpers --------
    def _features_to_array(self, features: dict) -> np.ndarray:
        """Convert features dict -> 2D numpy array in the correct column order."""
        if self.feature_names_:
            row = [features.get(k, 0.0) for k in self.feature_names_]
        else:
            row = list(features.values())
        return np.array(row, dtype=float).reshape(1, -1)
    
    def _compute_metrics(self, X_te, y_te) -> dict:
        if self.MODEL_TYPE == "classification":
            y_pred = self.model.predict(X_te)
            metrics = {
                "accuracy": round(float(accuracy_score(y_te, y_pred)), 4),
                "prediction": round(float(precision_score(y_te, y_pred, zero_division=0)), 4),
                "recall": round(float(recall_score(y_te, y_pred, zero_division=0)), 4),
                "f1": round(float(f1_score(y_te, y_pred, zero_division=0)), 4),
            }
            try:
                y_proba = self.model.predict_proba(X_te)[:, 1]
                metrics["roc_auc"] = round(float(roc_auc_score(y_te, y_proba)), 4)
            except Exception:
                pass 
        else:
            y_pred = self.model.predict(X_te)
            metrics = {
                "mae": round(float(mean_absolute_error(y_te, y_pred)), 4),
                "r2": round(float(r2_score(y_te,y_pred)), 4),
            }
        return metrics 
    
    def _stub_prediction(self, features: dict) -> dict:
        return {
            "score": 0.5,
            "risk_level": "MEDIUM",
            "top_reasons": ["Model not yet trained - using default prediction"],
            "stub": True,
        }
    
    @staticmethod
    def risk_level(score: float) -> str:
        if score >= 0.70: return "HIGH"
        if score >= 0.40: return "MEDIUM"
        return "LOW"

