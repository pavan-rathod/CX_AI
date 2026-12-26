"""
ModelTrainer - orchestrates full training runs for all 4 models.

Responsibilities:
    1. Load real data from the backend PostgreSQL via REST (if available)
    2. Fall back to synthetic data when real data is insufficient
    3. Train each model, evaluate, save weights
    4. Generate a training report (metrics, feature importance, data stats)
    5. Support scheduled retraining (called by admin API or cron)

Usage:
    from trainers.model_trainer import ModelTrainer
    trainer = ModelTrainer()
    report = trainer.train_all()
"""
import logging
import json 
import os 
from datetime import datetime, timezone
from typing import Optional

import pandas as pd 
import numpy as np 
import requests 

from config import config
from feature_engineering.feature_builder import FeatureBuilder
from models.churn.churn_model import ChurnModel
from models.escalation.escalation_model import EscalationModel
from models.csat.csat_model import CSATModel
from models.resolution_time.resolution_time_model import ResolutionTimeModel

logger = logging.getLogger(__name__)

class ModelTrainer:
    MIN_SAMPLES = config.MIN_TRAINING_SAMPLES

    def __init__(self, saved_models_dir: str = None):
        self.dir = saved_models_dir or config.SAVED_MODELS_DIR
        self.models = {
            "churn": ChurnModel(self.dir),
            "escalation": EscalationModel(self.dir),
            "csat": CSATModel(self.dir),
            "resolution_time": ResolutionTimeModel(self.dir),
        }

    # --- Train all ------------------
    def train_all(self, force_synthetic: bool = False) -> dict:
        """
        Train (or retrain) all 4 models.
        Returns a full training report dict.
        """
        report = {
            "started_at": datetime.now(timezone.utc).isoformat(),
            "models": {},
            "data_source": "unknown",
        }

        for name, model in self.models.items():
            logger.info("Training %s...", name)
            try:
                df, source = self._load_data(name, force_synthetic)
                metrics = model.train(df)
                model.save()
                report["models"][name] = {
                    "status": "success",
                    "samples": len(df),
                    "data_source": source,
                    "metrics": metrics,
                    "trained_at": model.trained_at_,
                }
                logger.info("✅ %s trained | samples=%d metrics=%s", name, len(df), metrics)
            except Exception as exc:
                logger.error("❌ %s training failed: %s", name, exc)
                report["models"][name] = {
                    "status": "error",
                    "error": str(exc),
                }

        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        report["data_source"] = self._majority_source(report["models"])
        self._save_report(report)
        return report
    
    # --- Train single --------------
    def train_single(self, model_type: str, df: Optional[pd.DataFrame] = None, force_synthetic: bool = False) -> dict:
        """Train (or retrain) one specific model."""
        if model_type not in self.models:
            raise ValueError(f"Unknown model_type: {model_type}")
        
        model = self.models[model_type]
        if df is None:
            df, source = self._load_data(model_type, force_synthetic)
        else:
            source = "provided"
        
        metrics = model.train(df)
        model.save()
        return {
            "model_type": model_type,
            "status": "success",
            "samples": len(df),
            "data_source": source,
            "metrics": metrics,
            "trained_at": model.trained_at_,
        }
    
    # --- Evaluate -----------------
    def evaluate_all(self) -> dict:
        """
        Run evaluation on held-out synthetic data for all 4 models.
        Returns metrics dict per model.
        """
        results = {}
        for name, model in self.models.items():
            try:
                df, _ = self._load_data(name, force_synthetic=True)
                # Use last 20% as eval set 
                eval_df = df.iloc[int(len(df) * 0.8):]
                metrics = model.evaluate(eval_df)
                results[name] = {"status":"ok","metrics":metrics,"eval_samples":len(eval_df)}
            except Exception as exc:
                results[name] = {"status":"error","error":str(exc)}
        return results
    
    # --- Data loading --------------
    def _load_data(self, model_type: str, force_synthetic: bool = False) -> tuple[pd.DataFrame, str]:
        """
        Try to load real data from backend.
        Fall back to synthetic data if:
            - force_synthetic is True
            - backend is unreachable
            - real data has fewer than MIN_SAMPLES rows
        """
        if not force_synthetic:
            real_df = self._fetch_real_data(model_type)
            if real_df is not None and len(real_df) >= self.MIN_SAMPLES:
                logger.info("Using real data for %s (%d rows)", model_type, len(real_df))
                return real_df, "real"
            
        n = max(self.MIN_SAMPLES, 600)
        logger.info("Using synthetic data for %s (%d rows)", model_type, n)
        return FeatureBuilder.generate_synthetic_training_data(n, model_type), "synthetic"
    
    def _fetch_real_data(self, model_type: str) -> Optional[pd.DataFrame]:
        """
        Fetch historical trainig data from the Flask backend.
        Endpoint: GET /api/v1/admin/ml-training-data?model_type=<type>
        """
        try:
            url = f"{config.BACKEND_URL}/api/v1/admin/ml-training-data"
            resp = requests.get(url, params={"model_type": model_type}, timeout=10)
            if resp.status_code == 200:
                rows = resp.json().get("data",{}).get("rows", [])
                if rows:
                    return pd.DataFrame(rows)
        except requests.exceptions.ConnectionError:
            logger.debug("Backend unavailable - cannot fetch real training data")
        except Exception as exc:
            logger.warning("Real data fetch failed for %s: %s", model_type, exc)
        return None
    
    # --- Helpers -----------------
    @staticmethod
    def _majority_source(models_report: dict) -> str:
        sources = [v.get("data_source", "unknown") for v in models_report.values() if "data_source" in v]
        return max(set(sources), key=sources.count) if sources else "unknown"
    
    def _save_report(self, report: dict):
        os.makedirs(self.dir, exist_ok=True)
        path = os.path.join(self.dir, "last_training_report.json")
        with open(path, "w") as f:
            json.dump(report, f, indent=2)
        logger.info("Training report saved to %s", path)

    def load_last_report(self) -> Optional[dict]:
        path = os.path.join(self.dir, "last_training_report.json")
        if not os.path.exists(path):
            return None 
        with open(path) as f:
            return json.load(f)

         