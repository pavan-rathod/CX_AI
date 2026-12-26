# ----------------------------------------------
# PREDICTOR REGISTRY (orchestrates all 4 models)
# ----------------------------------------------

"""
PredictorRegistry - loads and manages all 4 ML models.

Startup sequence:
    1. Instantiate all model classes 
    2. Try to load saved weights from disk 
    3. If no weights found -> train on synthetic data (Phase 1 bootstrap)
    4. Expose a unified predict() interface
"""

import logging
import os 
from config import config 
from models.churn.churn_model import ChurnModel
from models.escalation.escalation_model import EscalationModel
from models.csat.csat_model import CSATModel 
from models.resolution_time.resolution_time_model import ResolutionTimeModel
from explainability.explainer import ExplainabilityEngine

logger = logging.getLogger(__name__)

class PredictorRegistry:

    def __init__(self, saved_models_dir: str = None):
        self.dir = saved_models_dir or config.SAVED_MODELS_DIR
        self.churn = ChurnModel(self.dir)
        self.escalation = EscalationModel(self.dir)
        self.csat = CSATModel(self.dir)
        self.resolution = ResolutionTimeModel(self.dir)
        self.explainer = ExplainabilityEngine()
        self._initialized = False 

    # -- Bootstrap ------------------
    def initialize(self, force_retrain: bool = False):
        """
        Load saved models or train on synthetic data if none exist.
        Called once at service startup.
        """
        logger.info("Initialising PredictorRegistry...")
        for name, model in self._all_models():
            if not force_retrain and model.load():
                logger.info(" ✅ %s loaded from disk", name)
            else:
                logger.info(" 🔁 %s training on synthetic data...", name)
                try:
                    metrics = model.train_on_synthetic(n_samples=600)
                    model.save()
                    logger.info(" ✅ %s trained | metrics=%s", name, metrics)
                except Exception as exc:
                    logger.error(" ❌ %s training failed: %s", name, exc)

        self._initialized = True 
        logger.info("PredictorRegistry ready - all models loaded.")

    # --- Unified predict -----------
    def predict_churn(self, user_stats: dict, explain: bool = True) -> dict:
        result = self.churn.predict_from_stats(user_stats)
        if explain and self.churn.is_trained_:
            from feature_engineering.feature_builder import FeatureBuilder
            features = FeatureBuilder.build_churn_features(user_stats)
            result["explanation"] = self.explainer.explain(self.churn, features)
        return result

    def predict_escalation(self, ticket_data: dict, explain: bool = True) -> dict:
        result = self.escalation.predict_from_ticket(ticket_data)
        if explain and self.escalation.is_trained_:
            from feature_engineering.feature_builder import FeatureBuilder
            features = FeatureBuilder.build_escalation_features(ticket_data)
            result["explanation"] = self.explainer.explain(self.escalation, features)
        return result
    
    def predict_csat(self, ticket_data: dict, explain: bool = True) -> dict:
        result = self.csat.predict_from_ticket(ticket_data)
        if explain and self.csat.is_trained_:
            from feature_engineering.feature_builder import FeatureBuilder
            features = FeatureBuilder.build_csat_features(ticket_data)
            result["explanation"] = self.explainer.explain(self.csat, features)
        return result 
    
    def predict_resolution_time(self, ticket_data: dict, explain: bool = True) -> dict:
        result = self.resolution.predict_from_ticket(ticket_data)
        if explain and self.resolution.is_trained_:
            from feature_engineering.feature_builder import FeatureBuilder 
            features = FeatureBuilder.build_resolution_time_features(ticket_data)
            result["explanation"] = self.explainer.explain(self.resolution, features)
        return result
    
    def predict_all(self, user_stats: dict, ticket_data: dict) -> dict:
        """Run all 4 predictions in one call - used by the Kafka consumer."""
        return {
            "churn": self.predict_churn(user_stats, explain=False),
            "escalation": self.predict_escalation(ticket_data, explain=False),
            "csat": self.predict_csat(ticket_data, explain=False),
            "resolution_time": self.predict_resolution_time(ticket_data, explain=False),
        }
    
    # --- Retrain ------------------
    def retrain(self, model_type: str = "all", df=None) -> dict:
        targets = (
            list(self._all_models())
            if model_type == "all"
            else [(model_type, self._get_model(model_type))]
        )
        results = {}
        for name, model in targets:
            try:
                if df is not None:
                    metrics = model.train(df)
                else: 
                    metrics = model.train_on_synthetic()
                model.save()
                results[name] = {"status": "success", "metrics": metrics}
            except Exception as exc:
                results[name] = {"status": "error", "error": str(exc)}
        return results
    
    # --- Status ------------------
    def status(self) -> dict:
        return {
            name: {
                "trained": model.is_trained_,
                "trained_at": model.trained_at_,
                "metrics": model.train_metrics_,
                "version": model.MODEL_VERSION,
            }
            for name, model in self._all_models()
        }
    
    # --- Internal helper ------------
    def _all_models(self):
        return [
            ("churn", self.churn),
            ("escalation", self.escalation),
            ("csat", self.csat),
            ("resolution_time", self.resolution),
        ]
    
    def _get_model(self, name: str):
        return {
            "churn": self.churn, "escalation": self.escalation,
            "csat": self.csat, "resolution_time": self.resolution,
        }[name]
    
         