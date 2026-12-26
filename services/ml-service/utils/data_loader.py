"""
DataLoader - fetches, validates, and prepares training/inference data.

Sources:
    1. Backend REST API (real historical data - preferred)
    2. Local CSV files (manual data exports)
    3. Synthetic data (boostrap fallback via FeatureBuilder)

Validation:
    - Schema checks (required columns present)
    - Type enforcement (all features numeric)
    - Outlier capping (percentile-based)
    - Missing value imputation (median fill)
"""
import logging
import os 
from typing import Optional, Tuple

import numpy as np 
import pandas as pd 

from config import config
from feature_engineering.feature_builder import FeatureBuilder

logger = logging.getLogger(__name__)

# Required column sets per task 
_REQUIRED_COLS = {
    "churn": FeatureBuilder.churn_feature_names() + ["churned"],
    "escalation": FeatureBuilder.escalation_feature_names() + ["escalated"],
    "csat": FeatureBuilder.csat_feature_names() + ["csat_score"],
    "resolution_time": FeatureBuilder.resolution_time_feature_names() + ["resolution_hours"],
}

class DataLoader:
    def __init__(self, backend_url: str = None):
        self.backend_url = backend_url or config.BACKEND_URL

    # --- Primary entry point --------
    def load(self, task: str, csv_path: Optional[str] = None, min_rows: int = 50) -> Tuple[pd.DataFrame, str]:
        """
        Load data for `task` from the best available source.
        Returns (DataFrame, source_name).
        """
        #1. Try backend REST
        df = self._from_backend(task)
        if df is not None and len(df) >= min_rows:
            df = self._validate_and_clean(df, task)
            if df is not None:
                logger.info("Loaded %d rows from backend for task=%s", len(df), task)
                return df, "backend"
            
        #2. Try local CSV
        if csv_path and os.path.exists(csv_path):
            df = self._from_csv(csv_path, task)
            if df is not None and len(df) >= min_rows:
                logger.info("Loaded %d rows from CSV for task=%s", len(df), task)
                return df, "csv"
        
        #3. Synthetic fallback
        n = max(min_rows * 4, 600)
        df = FeatureBuilder.generate_synthetic_training_data(n, task)
        logger.info("Using synthetic data for task=%s (%d rows)", task, n)
        return df, "synthetic"
    
    # --- Validation & cleaning --------
    def _validate_and_clean(self, df: pd.DataFrame, task: str) -> Optional[pd.DataFrame]:
        required = _REQUIRED_COLS.get(task, [])
        missing = [c for c in required if c not in df.columns]
        if missing:
            logger.warning("Missing columns for task=%s: %s", task, missing)
            return None
        
        df = df[required].copy()

        # 1. Type enforcement
        for col in df.columns:
            try:
                df[col] = pd.to_numeric(df[col], errors="coerce")
            except Exception:
                pass
        
        # 2. Missing value imputation (median fill)
        for col in df.columns:
            if df[col].isnan().any():
                median = df[col].median()
                df[col].fillna(median if not np.isnan(median) else 0.0, inplace=True)

        # 3. Outlier capping at last-99th percentile for feature columns
        feature_cols = required[:-1]    # all except the label column
        for col in feature_cols:
            lo = df[col].quantile(0.01)
            hi = df[col].quantile(0.99)
            df[col] = df[col].clip(lo, hi)

        # 4. Drop rows where label is NaN
        label_col = required[-1]
        df = df.dropna(subset=[label_col])

        if len(df) == 0:
            logger.warning("No valid rows after cleaning for task=%s", task)
            return None
        
        return df 
    
    # --- Backend fetch --------------
    def _from_backend(self, task: str) -> Optional[pd.DataFrame]:
        try:
            import requests
            resp = requests.get(
                f"{self.backend_url}/api/v1/admin/ml-training-data",
                params = {"model_type": task},
                timeout = 15, 
            )
            if resp.status_code == 200:
                rows = resp.json().get("data", {}).get("rows", [])
                if rows:
                    return pd.DataFrame(rows)
        except Exception as exc:
            logger.debug("Backend data fetch failed for task=%s: %s", task, exc)
        return None
    
    # --- CSV fetch ----------------
    def _from_csv(self, path: str, task: str) -> Optional[pd.DataFrame]:
        try:
            df = pd.read_csv(path)
            logger.info("Read %d rows from %s", len(df), path)
            return self._validate_and_clean(df, task)
        except Exception as exc:
            logger.error("CSV read failed: %s", exc)
            return None
    
    # --- Inference data builder -----
    @staticmethod
    def build_inference_record(raw_feedback: dict, user_history: dict, ticket_data: dict) -> dict:
        """
        Builds a unified inference dict from raw API inputs.
        Combines feedback NLP output + user history + ticket metadata.
        """
        sentiment_map = {"POSITIVE": 1.0, "NEUTRAL": 0.5, "NEGATIVE": 0.0}
        return {
            # User-level (churn features)
            "avg_sentiment_score": sentiment_map.get(
                raw_feedback.get("sentiment_label", "NEUTRAL"), 0.5
            ),
            "negative_feedback_count": user_history.get("negative_count", 0),
            "total_feedback_count": user_history.get("total_count", 1),
            "escalation_count": user_history.get("escalation_count", 0),
            "unresolved_ticket_count": user_history.get("unresolved_count", 0),
            "resolved_ticket_count": user_history.get("resolved_count", 0),
            "avg_resolution_time_hours": user_history.get("avg_resolution_hours", 24),
            "days_since_last_contact": user_history.get("days_since_contact", 0),
            "days_since_first_contact": user_history.get("tenure_days", 1),
            "complaint_rate_7d": user_history.get("complaint_rate_7d", 0),
            "complaint_rate_30d": user_history.get("complaint_rate_30d", 0),
            "avg_emotion_score": 0.5,
            "critical_ticket_count": user_history.get("critical_count", 0),
            "csat_score": user_history.get("avg_csat", 0.5),
            # Ticket-level (escalation / CSAT / resolution features)
            "sentiment_score": raw_feedback.get("sentiment_score", 0.5),
            "sentiment_label": raw_feedback.get("sentiment_label", "NEUTRAL"),
            "emotion": raw_feedback.get("emotion", "neutral"),
            "severity": raw_feedback.get("severity", "MEDIUM"),
            "department": raw_feedback.get("department", "Customer Support"),
            "word_count": raw_feedback.get("word_count", 20),
            **ticket_data,
        }

        