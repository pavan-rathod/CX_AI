from werkzeug.security import generate_password_hash, check_password_hash
from app import db
from app.models.types import GUID
from app.models.mixins import BaseModel, TimestampMixin
from app.models.enums import UserRole

class User(db.Model, BaseModel, TimestampMixin):
    __tablename__ = "users"

    tenant_id = db.Column(GUID(), db.ForeignKey("tenants.id"), nullable=True, index=True)

    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=True)
    role = db.Column(db.String(50), nullable=False, default=UserRole.CUSTOMER.value, index=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    tenant = db.relationship("Tenant", back_populates="users")

    feedback_entries = db.relationship(
        "Feedback", back_populates="user", lazy="dynamic",
        foreign_keys="Feedback.user_id",
    )
    assigned_tickets = db.relationship(
        "Ticket", back_populates="agent", lazy="dynamic",
        foreign_keys="Ticket.assigned_to",
    )

    # Password helpers --------->
    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)
    
    # Factory / auth helpers ----->
    @classmethod
    def create(cls, email: str, password: str, role: str = UserRole.CUSTOMER.value,
               full_name: str = None, tenant_id=None) -> "User":
        user = cls(email=email.lower().strip(), role=role,
                   full_name=full_name, tenant_id=tenant_id)
        user.set_password(password)
        user.save()
        return user 
    
    @classmethod
    def authenticate(cls, email: str, password: str) -> "User | None":
        user = cls.query.filter_by(email=email.lower().strip()).first()
        if user and user.is_active and user.check_password(password):
            return user
        return None 
    
    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "tenant_id": str(self.tenant_id) if self.tenant_id else None,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
        }
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
        
    