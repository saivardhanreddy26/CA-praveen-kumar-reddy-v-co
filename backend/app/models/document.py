from datetime import datetime
import enum

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship

from app.database.base import Base
from app.models._enum_utils import pg_enum


class DocumentType(str, enum.Enum):
    BROKER_STATEMENT = "broker_statement"       # Morgan Stanley / Fidelity / Schwab RSU-ESPP statements
    FORM_16 = "form_16"
    FORM_26AS = "form_26as"
    BANK_STATEMENT = "bank_statement"
    GST_INVOICE = "gst_invoice"
    PURCHASE_INVOICE = "purchase_invoice"
    SALES_INVOICE = "sales_invoice"
    LEDGER_EXPORT = "ledger_export"
    PAYROLL_REGISTER = "payroll_register"
    OTHER = "other"


class DocumentStatus(str, enum.Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"


class Document(Base):
    """A file uploaded for a client (broker statement, Form 16, invoices, etc.)."""

    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    client_id = Column(Integer, ForeignKey("clients.id"), nullable=False, index=True)
    uploaded_by_user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    original_filename = Column(String, nullable=False)
    storage_path = Column(String, nullable=False)
    doc_type = Column(pg_enum(DocumentType, "document_type"), nullable=False, default=DocumentType.OTHER)
    status = Column(pg_enum(DocumentStatus, "document_status"), nullable=False, default=DocumentStatus.UPLOADED)

    # Whatever the extraction agent pulled out (holdings, transactions, dates, prices...).
    extracted_data = Column(JSON, nullable=True)

    uploaded_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    processed_at = Column(DateTime, nullable=True)

    client = relationship("Client", back_populates="documents")
