from sqlalchemy.orm import Session

from app.models.engagement import Engagement, EngagementStatus
from app.models.tax_computation import TaxComputation, ComputationType
from app.schemas.engagement import EngagementCreate


def create_engagement(db: Session, engagement: EngagementCreate) -> Engagement:
    new_engagement = Engagement(**engagement.model_dump())
    db.add(new_engagement)
    db.commit()
    db.refresh(new_engagement)
    return new_engagement


def get_engagement(db: Session, engagement_id: int):
    return db.query(Engagement).filter(Engagement.id == engagement_id).first()


def list_engagements_for_client(db: Session, client_id: int):
    return db.query(Engagement).filter(Engagement.client_id == client_id).all()


def set_status(db: Session, engagement: Engagement, status: EngagementStatus):
    engagement.status = status
    db.commit()
    db.refresh(engagement)
    return engagement


def save_computation(
    db: Session,
    engagement_id: int,
    computation_type: ComputationType,
    input_data: dict,
    result_data: dict,
    report_file_path: str | None = None,
    source_document_id: int | None = None,
) -> TaxComputation:
    computation = TaxComputation(
        engagement_id=engagement_id,
        source_document_id=source_document_id,
        computation_type=computation_type,
        input_data=input_data,
        result_data=result_data,
        report_file_path=report_file_path,
    )
    db.add(computation)
    db.commit()
    db.refresh(computation)
    return computation
