"""
Singleton model loader - loads heavy models once at startup,
then serves them from memory for every request.
"""
import logging
import threading

logger = logging.getLogger(__name__)
_lock = threading.Lock()

class ModelRegistry:
    """Thread-safe singleton that holds all loaded NLP models."""
    _instance = None 
    _models = {}

    def __new__(cls):
        if cls._instance is None:
            with _lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def get(self, key: str):
        return self._models.get(key)
    
    def set(self, key: str, model):
        self._models[key] = model
        logger.info("Model registered: %s", key)

    def is_loaded(self, key: str) -> bool:
        return key in self._models
    
    def list_loaded(self, key: str) -> bool:
        return key in self._models
    
    def list_loaded(self) -> list:
        return list(self._models.keys())
    
registry = ModelRegistry()

def load_sentiment_model(model_name: str):
    key = "sentiment"
    if registry.is_loaded(key):
        return registry.get(key)
    try:
        from transformers import pipeline # pyright: ignore[reportMissingImports]
        model = pipeline(
            "sentiment-analysis",
            model=model_name,
            truncation=True,
            max_length=512,
        )
        registry.set(key, model)
        logger.info("Sentiment model loaded: %s", model_name)
        return model
    except Exception as exc:
        logger.error("Failed to load sentiment model %s: %s", model_name, exc)
        return None
    
def load_emotion_model(model_name: str):
    key="emotion"
    if registry.is_loaded(key):
        return registry.get(key)
    try:
        from transformers import pipeline # pyright: ignore[reportMissingImports]
        model = pipeline(
            "text-classification",
            model=model_name,
            return_all_scores=True,
            truncation=True,
            max_length=512
        )
        registry.set(key, model)
        logger.info("Emotion model loaded: %s", model_name)
        return model
    except Exception as exc:
        logger.error("Failed to load emotion model %s: %s", model_name, exc)
        return None
    
def load_spacy_model(model_name: str):
    key = "spacy"
    if registry.is_loaded(key):
        return registry.get(key)
    try:
        import spacy # pyright: ignore[reportMissingImports]
        nlp = spacy.load(model_name)
        registry.set(key, nlp)
        logger.info("spaCy model loaded: %s", model_name)
        return nlp
    except Exception as exc:
        logger.error("Failed to load spaCy model %s: %s", model_name, exc)
        return None
    
def load_all_models(config):
    """Called once at service startup - loads all models into the registry."""
    logger.info("Loading NLP models...")
    load_sentiment_model(config.SENTIMENT_MODEL)
    load_emotion_model(config.EMOTION_MODEL)
    load_spacy_model(config.SPACY_MODEL)
    logger.info("All models loaded: %s", registry.list_loaded())