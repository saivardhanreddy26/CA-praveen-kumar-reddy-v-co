import os
import uuid

from sqlalchemy.orm import Session
from fastapi import UploadFile

from app.models.document import Document, DocumentType, DocumentStatus
from app.config import settings

UPLOAD_ROOT = settings.UPLOAD_DIR


def _ensure_upload_dir(client_id: int) -> str:
    path = os.path.join(UPLOAD_ROOT, str(client_id))
    os.makedirs(path, exist_ok=True)
    return path


def save_uploaded_file(
    db: Session,
    client_id: int,
    uploaded_by_user_id: int,
    file: UploadFile,
    doc_type: DocumentType = DocumentType.OTHER,
) -> Document:
    """Persist the uploaded file to disk and create its Document row
    (status=UPLOADED). Extraction/processing happens later via the
    income-tax (or other) agent workflow."""
    directory = _ensure_upload_dir(client_id)
    ext = os.path.splitext(file.filename or "")[1]
    stored_name = f"{uuid.uuid4().hex}{ext}"
    storage_path = os.path.join(directory, stored_name)

    with open(storage_path, "wb") as out:
        out.write(file.file.read())

    document = Document(
        client_id=client_id,
        uploaded_by_user_id=uploaded_by_user_id,
        original_filename=file.filename or stored_name,
        storage_path=storage_path,
        doc_type=doc_type,
        status=DocumentStatus.UPLOADED,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


def get_document(db: Session, document_id: int):
    return db.query(Document).filter(Document.id == document_id).first()


def list_documents_for_client(db: Session, client_id: int):
    return db.query(Document).filter(Document.client_id == client_id).all()


def mark_status(db: Session, document: Document, status: DocumentStatus, extracted_data=None):
    document.status = status
    if extracted_data is not None:
        document.extracted_data = extracted_data
    db.commit()
    db.refresh(document)
    return document
