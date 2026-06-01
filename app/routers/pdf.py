"""
PDF Router — the receptionist.

Defines all HTTP endpoints for PDF operations.
Responsibilities:
  - Accept the HTTP request
  - Let Pydantic validate the body (automatic via FastAPI)
  - Call the service layer
  - Return the right HTTP response

What it does NOT do: any business logic, any PDF-building logic.
"""
import io
import logging
import re

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from app.schemas.quotation import QuotationRequest
from app.services.pdf_service import generate_quotation_pdf
from app.utils.exceptions import PDFServiceException
from app.utils.limiter import limiter
from app.utils.response import success

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["PDF Generation"])

_SAFE_FILENAME = re.compile(r"[^a-zA-Z0-9\-.]")


@router.post(
    "/generate-pdf",
    summary="Generate a quotation PDF",
    description=(
        "Accepts quotation data and returns a downloadable PDF file. "
        "The PDF is streamed directly — no file is stored on the server."
    ),
    responses={
        200: {"content": {"application/pdf": {}}, "description": "PDF file"},
        422: {"description": "Validation error — check your request body"},
        429: {"description": "Rate limit exceeded"},
        500: {"description": "PDF generation failed"},
    },
)
@limiter.limit("10/minute")
async def generate_pdf(request: Request, body: QuotationRequest):
    """
    POST /api/v1/generate-pdf
    Body: QuotationRequest JSON
    Returns: PDF file download
    """
    logger.info(f"PDF request received | quotation={body.quotation_number}")

    try:
        pdf_bytes = await generate_quotation_pdf(body)
    except PDFServiceException as e:
        logger.warning(f"Service error | code={e.error_code} | {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception:
        logger.exception(f"Unexpected error generating PDF for {body.quotation_number}")
        raise HTTPException(status_code=500, detail="PDF generation failed unexpectedly")

    safe_number = _SAFE_FILENAME.sub("", body.quotation_number)
    filename = f"quotation-{safe_number}.pdf"

    return StreamingResponse(
        content=io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.post(
    "/validate",
    summary="Validate quotation data without generating PDF",
    response_model=dict,
)
async def validate_quotation(request: QuotationRequest):
    """
    Dry-run endpoint.
    Validates the request and returns computed totals — useful for
    frontend previews before committing to full PDF generation.
    """
    return success(
        message="Quotation data is valid",
        data={
            "quotation_number": request.quotation_number,
            "client_name": request.client_name,
            "item_count": len(request.items),
            "grand_total": request.grand_total,
            "currency": request.currency.value,
        },
    )
