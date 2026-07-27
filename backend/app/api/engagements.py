from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.engagement import EngagementCreate, EngagementResponse
from app.services.client_service import get_client
from app.services.engagement_service import (
    create_engagement, get_engagement, list_engagements_for_client,
)

router = APIRouter(prefix="/engagements", tags=["Engagements"])


@router.post("/", response_model=EngagementResponse)
def add_engagement(
    engagement: EngagementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not get_client(db, engagement.client_id):
        raise HTTPException(status_code=404, detail="Client not found")
    return create_engagement(db, engagement)


@router.get("/client/{client_id}", response_model=list[EngagementResponse])
def get_client_engagements(
    client_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_engagements_for_client(db, client_id)


@router.get("/{engagement_id}", response_model=EngagementResponse)
def get_engagement_detail(
    engagement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    engagement = get_engagement(db, engagement_id)
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    return engagement
