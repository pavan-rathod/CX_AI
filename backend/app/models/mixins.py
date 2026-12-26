import uuid
from datetime import datetime

from app import db
from app.models.types import GUID


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class BaseModel:
    """UUID primary key + save/delete helpers for every model."""
    id = db.Column(GUID(), primary_key=True, default=uuid.uuid4)

    def save(self):
        db.session.add(self)
        db.session.commit()
        return self

    def delete(self):
        db.session.delete(self)
        db.session.commit()
