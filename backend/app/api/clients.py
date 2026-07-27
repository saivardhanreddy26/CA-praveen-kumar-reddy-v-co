from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse
from app.services.client_service import (
    create_client, get_client, get_client_by_email, list_clients, update_client,
)

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post("/", response_model=ClientResponse)
def add_client(
    client: ClientCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if get_client_by_email(db, client.email):
        raise HTTPException(status_code=400, detail="A client with this email already exists")
    return create_client(db, client, created_by_user_id=current_user.id)


@router.get("/", response_model=list[ClientResponse])
def get_clients(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_clients(db, skip, limit)


@router.get("/{client_id}", response_model=ClientResponse)
def get_client_detail(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = get_client(db, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.patch("/{client_id}", response_model=ClientResponse)
def patch_client(
    client_id: int,
    updates: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client = update_client(db, client_id, updates)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client
