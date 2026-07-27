from datetime import datetime
import enum

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.models._enum_utils import pg_enum


class ComputationType(str, enum.Enum):
    SCHEDULE_FA = "schedule_fa"
    CAPITAL_GAINS = "capital_gains"
    SCHEDULE_FSI_TR = "schedule_fsi_tr"
    GST_LIABILITY = "gst_liability"
    TDS_LIABILITY = "tds_liability"


class TaxComputation(Base):
    """One computed result (Schedule FA row set, a capital gains lot table, etc.)
    belonging to an engagement, with the inputs/assumptions kept alongside the
    result so a reviewer can see exactly how a number was derived."""

    __tablename__ = "tax_computations"

    id = Column(Integer, primary_key=True, index=True)

    engagement_id = Column(Integer, ForeignKey("engagements.id"), nullable=False, index=True)
    source_document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)

    computation_type = Column(pg_enum(ComputationType, "computation_type"), nullable=False)

    # Structured inputs/assumptions (share counts, prices, FX rates, source citations...)
    input_data = Column(JSON, nullable=True)
    # Structured results (initial/peak/closing values, LTCG/STCG splits, etc.)
    result_data = Column(JSON, nullable=True)

    # Populated once a report workbook has been generated for this computation.
    report_file_path = Column(String, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    engagement = relationship("Engagement", back_populates="computations")
