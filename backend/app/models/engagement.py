from datetime import datetime
import enum

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.models._enum_utils import pg_enum


class EngagementType(str, enum.Enum):
    INCOME_TAX_RETURN = "income_tax_return"   # ITR filing, incl. Schedule FA / Capital Gains
    GST_RETURN = "gst_return"
    TDS_RETURN = "tds_return"
    BOOKKEEPING = "bookkeeping"
    STATUTORY_AUDIT = "statutory_audit"
    ADVISORY = "advisory"
    OTHER = "other"


class EngagementStatus(str, enum.Enum):
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    AWAITING_CLIENT = "awaiting_client"
    REVIEW = "review"
    COMPLETED = "completed"


class Engagement(Base):
    """A unit of work for a client: one ITR filing, one GST period, one audit, etc."""

    __tablename__ = "engagements"

    id = Column(Integer, primary_key=True, index=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    assigned_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    engagement_type = Column(pg_enum(EngagementType, "engagement_type"), nullable=False)
    # e.g. "AY 2026-27" for income tax, "Jul-2026" for a monthly GST return, etc.
    period_label = Column(String, nullable=True)

    status = Column(pg_enum(EngagementStatus, "engagement_status"), nullable=False, default=EngagementStatus.OPEN)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    client = relationship("Client", back_populates="engagements")
    computations = relationship("TaxComputation", back_populates="engagement", cascade="all, delete-orphan")
