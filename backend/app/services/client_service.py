from sqlalchemy.orm import Session

from app.models.client import Client
from app.schemas.client import ClientCreate, ClientUpdate


def get_client(db: Session, client_id: int):
    return db.query(Client).filter(Client.id == client_id).first()


def get_client_by_email(db: Session, email: str):
    return db.query(Client).filter(Client.email == email).first()


def list_clients(db: Session, skip: int = 0, limit: int = 100):
    return db.query(Client).offset(skip).limit(limit).all()


def create_client(db: Session, client: ClientCreate, created_by_user_id: int):
    new_client = Client(
        **client.model_dump(),
        created_by_user_id=created_by_user_id,
    )
    db.add(new_client)
    db.commit()
    db.refresh(new_client)
    return new_client


def update_client(db: Session, client_id: int, updates: ClientUpdate):
    client = get_client(db, client_id)
    if not client:
        return None
    for field, value in updates.model_dump(exclude_unset=True).items():
        setattr(client, field, value)
    db.commit()
    db.refresh(client)
    return client
