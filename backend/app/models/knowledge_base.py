from app import db 
from app.models.types import GUID
from app.models.mixins import BaseModel, TimestampMixin

class KnowledgeBaseDoc(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "knowledge_base_docs"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)

    # Matches the metadata.doc_id used in ChromaDB chunks (Module 9)
    doc_id = db.Column(db.String(255), unique=True, nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False)
    doc_type = db.Column(db.String(50), nullable=False, default="faq")  # faq/sop/manual/policy/ticket
    source_path = db.Column(db.String(500), nullable=True)

    chunk_count = db.Column(db.Integer, default=0)
    content_hash = db.Column(db.String(64), nullable=True)      # re-ingest dedup
    content = db.Column(db.Text, nullable=True)                 # full text (powers keyword search when ChromaDB is off)

    is_active = db.Column(db.Boolean, default=True, nullable=False)

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "doc_id": self.doc_id,
            "title": self.title,
            "doc_type": self.doc_type,
            "source_path": self.source_path,
            "chunk_count": self.chunk_count,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<KnowledgeBaseDoc {self.title} ({self.doc_type})>"
    
    