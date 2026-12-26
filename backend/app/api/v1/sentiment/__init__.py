"""Sentiment API"""
from flask import Blueprint     #pyright: ignore

sentiment_bp = Blueprint("sentiment", __name__)

from app.api.v1.sentiment import routes     #pyright: ignore


