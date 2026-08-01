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
from app.workflows.gst.gst_workflow import run_gst_workflow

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


class RunGSTRequest(BaseModel):
    engagement_id: int
    period_label: str
    sales_document_id: int | None = None
    purchase_document_id: int | None = None


class RunGSTResponse(BaseModel):
    gst_computation_id: int | None = None
    report_path: str
    errors: list[str]


@router.post("/gst/run", response_model=RunGSTResponse)
def run_gst(
    request: RunGSTRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not request.sales_document_id and not request.purchase_document_id:
        raise HTTPException(status_code=400, detail="Provide at least one of sales_document_id/purchase_document_id")

    engagement = get_engagement(db, request.engagement_id)
    if not engagement:
        raise HTTPException(status_code=404, detail="Engagement not found")

    sales_document = None
    if request.sales_document_id:
        sales_document = get_document(db, request.sales_document_id)
        if not sales_document:
            raise HTTPException(status_code=404, detail="Sales document not found")
        if sales_document.client_id != engagement.client_id:
            raise HTTPException(status_code=400, detail="Sales document and engagement belong to different clients")

    purchase_document = None
    if request.purchase_document_id:
        purchase_document = get_document(db, request.purchase_document_id)
        if not purchase_document:
            raise HTTPException(status_code=404, detail="Purchase document not found")
        if purchase_document.client_id != engagement.client_id:
            raise HTTPException(status_code=400, detail="Purchase document and engagement belong to different clients")

    for doc in (sales_document, purchase_document):
        if doc:
            mark_status(db, doc, DocumentStatus.PROCESSING)

    safe_period = request.period_label.replace("/", "-").replace(" ", "_")
    report_out_path = os.path.join(
        settings.REPORTS_DIR, str(engagement.client_id),
        f"gst_summary_{safe_period}_{engagement.id}.xlsx",
    )

    try:
        state = run_gst_workflow(
            period_label=request.period_label,
            sales_document_path=sales_document.storage_path if sales_document else None,
            purchase_document_path=purchase_document.storage_path if purchase_document else None,
            report_out_path=report_out_path,
        )
    except Exception as e:  # noqa: BLE001
        for doc in (sales_document, purchase_document):
            if doc:
                mark_status(db, doc, DocumentStatus.FAILED)
        raise HTTPException(status_code=500, detail=f"Workflow failed: {e}") from e

    if sales_document:
        mark_status(db, sales_document, DocumentStatus.PROCESSED, extracted_data=state.get("sales_extracted"))
    if purchase_document:
        mark_status(db, purchase_document, DocumentStatus.PROCESSED, extracted_data=state.get("purchase_extracted"))

    gst_computation_id = None
    liability = state.get("liability_result")
    itc = state.get("itc_result")
    if liability or itc:
        computation = save_computation(
            db, engagement_id=request.engagement_id,
            computation_type=ComputationType.GST_LIABILITY,
            input_data={
                "period_label": request.period_label,
                "sales_document_id": request.sales_document_id,
                "purchase_document_id": request.purchase_document_id,
            },
            result_data={
                "liability": {
                    "total_taxable_value": liability.total_taxable_value,
                    "output_tax": liability.output_tax,
                    "itc_claimed": liability.itc_claimed,
                    "net_payable": liability.net_payable,
                } if liability else None,
                "itc": {
                    "total_input_tax": itc.total_input_tax,
                    "total_eligible_itc": itc.total_eligible_itc,
                    "total_blocked_itc": itc.total_blocked_itc,
                } if itc else None,
            },
            report_file_path=state.get("report_path"),
            source_document_id=request.sales_document_id or request.purchase_document_id,
        )
        gst_computation_id = computation.id

    return RunGSTResponse(
        gst_computation_id=gst_computation_id,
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
