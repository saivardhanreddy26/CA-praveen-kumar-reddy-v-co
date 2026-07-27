from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database.base import Base


class Client(Base):
    """A firm's client. Optionally linked to a login (users.id) for client-portal
    access; always linked to the staff user who added them."""

    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    phone = Column(String, nullable=True)
    pan = Column(String, nullable=True, index=True)  # Indian PAN, e.g. ABCDE1234F

    address_line1 = Column(String, nullable=True)
    address_line2 = Column(String, nullable=True)
    city = Column(String, nullable=True)
    state = Column(String, nullable=True)
    postal_code = Column(String, nullable=True)
    country = Column(String, nullable=True, default="India")

    # If the client also has portal login access, this points at their user row.
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, unique=True)

    # Staff member who created/owns this client record.
    created_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")
    engagements = relationship("Engagement", back_populates="client", cascade="all, delete-orphan")
