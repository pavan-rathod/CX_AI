"""RAG API"""
from flask import Blueprint     #pyright: ignore

rag_bp = Blueprint("rag", __name__)

from app.api.v1.rag import routes   #pyright: ignore