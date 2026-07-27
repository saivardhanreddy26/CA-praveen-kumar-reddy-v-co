import os

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.models.document import DocumentStatus
from app.models.tax_computation import ComputationType, TaxComputation
from app.services.document_service import get_document, mark_status
from app.services.engagement_service import get_engagement, save_computation
from app.workflows.income_tax.schedule_fa_workflow import run_income_tax_workflow

router = APIRouter(prefix="/tax", tags=["Tax Computations"])


class RunScheduleFARequest(BaseModel):
    document_id: int
    engagement_id: int
    year: int
    company_address: str = ""
    company_zip: str = ""


class RunScheduleFAResponse(BaseModel):
    schedule_fa_computation_id: int | None = None
    capital_gains_computation_id: int | None = None
    report_path: str
    errors: list[str]


@router.post("/schedule-fa/run", response_model=RunScheduleFAResponse)
def run_schedule_fa(
    request: RunScheduleFARequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = get_document(db, request.document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    engagement = get_engagement(db, request.engagement_id)
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")
    if engagement.client_id != document.client_id:
        raise HTTPException(status_code=400, detail="Document and engagement belong to different clients")

    mark_status(db, document, DocumentStatus.PROCESSING)

    report_out_path = os.path.join(
        settings.REPORTS_DIR, str(document.client_id),
        f"schedule_fa_cg_{request.year}_{document.id}.xlsx",
    )

    try:
        state = run_income_tax_workflow(
            document_path=document.storage_path,
            year=request.year,
            company_address=request.company_address,
            company_zip=request.company_zip,
            report_out_path=report_out_path,
        )
    except Exception as e:  # noqa: BLE001
        mark_status(db, document, DocumentStatus.FAILED)
        raise HTTPException(status_code=500, detail=f"Workflow failed: {e}") from e

    mark_status(db, document, DocumentStatus.PROCESSED, extracted_data=state.get("extracted"))

    fa_computation_id = None
    if state.get("fa_results"):
        fa_computation = save_computation(
            db, engagement_id=request.engagement_id,
            computation_type=ComputationType.SCHEDULE_FA,
            input_data={"checkpoints_source": "document_extraction"},
            result_data=[
                {
                    "entity_name": r.entity_name,
                    "country": r.country,
                    "address": r.address,
                    "zip_code": r.zip_code,
                    "initial_value_inr": r.initial_value_inr,
                    "peak_value_inr": r.peak_value_inr,
                    "closing_value_inr": r.closing_value_inr,
                    "peak_is_estimate": r.peak_is_estimate,
                }
                for r in state["fa_results"]
            ],
            report_file_path=state.get("report_path"),
            source_document_id=document.id,
        )
        fa_computation_id = fa_computation.id

    cg_computation_id = None
    if state.get("cg_results"):
        cg_computation = save_computation(
            db, engagement_id=request.engagement_id,
            computation_type=ComputationType.CAPITAL_GAINS,
            input_data={"lots_source": "document_extraction"},
            result_data=[
                {
                    "lot_label": r.lot_label,
                    "quantity": r.quantity,
                    "classification": r.classification,
                    "gain_inr": r.gain_inr,
                }
                for r in state["cg_results"]
            ],
            report_file_path=state.get("report_path"),
            source_document_id=document.id,
        )
        cg_computation_id = cg_computation.id

    return RunScheduleFAResponse(
        schedule_fa_computation_id=fa_computation_id,
        capital_gains_computation_id=cg_computation_id,
        report_path=state.get("report_path", ""),
        errors=state.get("errors", []),
    )


@router.get("/report/{computation_id}/download")
def download_report(
    computation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    computation = db.query(TaxComputation).filter(TaxComputation.id == computation_id).first()
    if not computation or not computation.report_file_path:
        raise HTTPException(status_code=404, detail="Report not found")
    if not os.path.exists(computation.report_file_path):
        raise HTTPException(status_code=404, detail="Report file is missing on disk")
    return FileResponse(
        computation.report_file_path,
        filename=os.path.basename(computation.report_file_path),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
