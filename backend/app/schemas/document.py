from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel

from app.models.document import DocumentType, DocumentStatus


class DocumentResponse(BaseModel):
    id: int
    client_id: int
    uploaded_by_user_id: int
    original_filename: str
    doc_type: DocumentType
    status: DocumentStatus
    extracted_data: Optional[Any] = None
    uploaded_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True
