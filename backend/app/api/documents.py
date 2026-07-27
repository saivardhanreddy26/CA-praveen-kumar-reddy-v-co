from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.document import DocumentType
from app.schemas.document import DocumentResponse
from app.services.client_service import get_client
from app.services.document_service import save_uploaded_file, list_documents_for_client

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload", response_model=DocumentResponse)
def upload_document(
    client_id: int = Form(...),
    doc_type: DocumentType = Form(DocumentType.OTHER),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not get_client(db, client_id):
        raise HTTPException(status_code=404, detail="Client not found")

    return save_uploaded_file(
        db, client_id=client_id, uploaded_by_user_id=current_user.id,
        file=file, doc_type=doc_type,
    )


@router.get("/client/{client_id}", response_model=list[DocumentResponse])
def get_client_documents(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_documents_for_client(db, client_id)
