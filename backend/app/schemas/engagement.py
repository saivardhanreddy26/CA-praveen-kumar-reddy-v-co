from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.engagement import EngagementType, EngagementStatus


class EngagementCreate(BaseModel):
    client_id: int
    engagement_type: EngagementType
    period_label: Optional[str] = None
    assigned_to_user_id: Optional[int] = None


class EngagementResponse(BaseModel):
    id: int
    client_id: int
    engagement_type: EngagementType
    period_label: Optional[str] = None
    status: EngagementStatus
    assigned_to_user_id: Optional[int] = None
    created_at: datetime

    class Config:
        from_attributes = True
