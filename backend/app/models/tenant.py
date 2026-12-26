from app import db 
from app.models.mixins import BaseModel, TimestampMixin

class Tenant(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "tenants"

    name = db.Column(db.String(255), nullable=False)
    slug = db.Column(db.String(100), unique=True, nullable=False, index=True)
    industry = db.Column(db.String(50), nullable=False, default="saas") 
    plan = db.Column(db.String(50), nullable=False, default="free")
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    users = db.relationship("User", back_populates="tenant", lazy="dynamic")
    feedback_entries = db.relationship("Feedback", back_populates="tenant", lazy="dynamic")

    @classmethod
    def get_default(cls):
        """The single tenant used when MULTI_TENANT_ENABLED is false (created on first use)."""
        tenant = cls.query.filter_by(slug="demo").first()
        if tenant is None:
            tenant = cls(name="Demo Company", slug="demo", industry="saas", plan="starter")
            db.session.add(tenant)
            db.session.flush()
        return tenant

    def to_dict(self):
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "industry": self.industry,
            "plan": self.plan,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<Tenant {self.slug}>"
