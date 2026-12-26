"""Tickets API"""
from flask import Blueprint

tickets_bp = Blueprint("tickets", __name__)

from app.api.v1.tickets import routes  # noqa: E402,F401
