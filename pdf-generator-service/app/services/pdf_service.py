"""
PDF Service — the brain of the microservice.

This layer knows nothing about HTTP. It receives validated Python objects
and returns raw PDF bytes. That separation means:
- You can swap the PDF library without touching the router
- You can unit test this without spinning up a server
- You can call this from a queue worker, CLI, or test — not just HTTP
"""
import asyncio
import io
import logging
from datetime import datetime

from fastapi.concurrency import run_in_threadpool
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
)

from app.config import settings
from app.schemas.quotation import QuotationRequest
from app.utils.exceptions import PDFGenerationError

logger = logging.getLogger(__name__)

_STYLES = getSampleStyleSheet()

_TITLE_STYLE = ParagraphStyle(
    "QuotTitle",
    parent=_STYLES["Heading1"],
    fontSize=20,
    spaceAfter=4,
)
_LABEL_STYLE = ParagraphStyle(
    "QuotLabel",
    parent=_STYLES["Normal"],
    fontSize=9,
    textColor=colors.grey,
)
_VALUE_STYLE = ParagraphStyle(
    "QuotValue",
    parent=_STYLES["Normal"],
    fontSize=10,
)
_NOTES_STYLE = ParagraphStyle(
    "QuotNotes",
    parent=_STYLES["Normal"],
    fontSize=9,
    textColor=colors.darkgrey,
    leftIndent=6,
)


def _build_pdf(data: QuotationRequest) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=20 * mm,
        rightMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    story = []

    # --- Header ---
    story.append(Paragraph("QUOTATION", _TITLE_STYLE))
    story.append(Spacer(1, 2 * mm))

    meta_data = [
        ["Quotation No.", data.quotation_number, "Client", data.client_name],
        ["Valid Until", data.valid_until.strftime("%d %B %Y"), "Email", data.client_email or "—"],
        ["Currency", data.currency.value, "Generated", datetime.utcnow().strftime("%d %B %Y, %H:%M UTC")],
    ]

    meta_table = Table(meta_data, colWidths=[35 * mm, 60 * mm, 25 * mm, 70 * mm])
    meta_table.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.grey),
        ("TEXTCOLOR", (2, 0), (2, -1), colors.grey),
        ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
        ("FONTNAME", (3, 0), (3, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 6 * mm))

    # --- Line items table ---
    col_widths = [95 * mm, 22 * mm, 28 * mm, 28 * mm]
    header = ["Description", "Qty", "Unit Price", "Total"]
    rows = [header]

    for item in data.items:
        rows.append([
            item.description,
            f"{item.quantity:g}",
            f"{item.unit_price:,.2f}",
            f"{item.total:,.2f}",
        ])

    # Grand total row
    rows.append(["", "", "Grand Total", f"{data.grand_total:,.2f}"])

    items_table = Table(rows, colWidths=col_widths)
    items_table.setStyle(TableStyle([
        # Header row
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2C3E50")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 6),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        # Body rows
        ("FONTSIZE", (0, 1), (-1, -2), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#F2F3F4")]),
        ("BOTTOMPADDING", (0, 1), (-1, -2), 5),
        ("TOPPADDING", (0, 1), (-1, -2), 5),
        # Grand total row
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 10),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.HexColor("#2C3E50")),
        ("TOPPADDING", (0, -1), (-1, -1), 6),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 6),
        # Alignment
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        # Grid
        ("GRID", (0, 0), (-1, -2), 0.5, colors.HexColor("#BDC3C7")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#2C3E50")),
    ]))
    story.append(items_table)

    # --- Notes ---
    if data.notes:
        story.append(Spacer(1, 6 * mm))
        story.append(Paragraph("Notes", _STYLES["Heading3"]))
        story.append(Paragraph(data.notes, _NOTES_STYLE))

    doc.build(story)
    return buf.getvalue()


async def generate_quotation_pdf(data: QuotationRequest) -> bytes:
    """
    Orchestrates the full pipeline:
      QuotationRequest → PDF bytes

    ReportLab is synchronous; it runs in a thread pool so it cannot block
    the event loop. asyncio.wait_for enforces PDF_TIMEOUT_SECONDS.
    """
    logger.info(
        f"Starting PDF generation | quotation={data.quotation_number} | client={data.client_name}"
    )

    try:
        pdf_bytes = await asyncio.wait_for(
            run_in_threadpool(_build_pdf, data),
            timeout=settings.PDF_TIMEOUT_SECONDS,
        )
    except asyncio.TimeoutError:
        raise PDFGenerationError(
            f"PDF generation timed out after {settings.PDF_TIMEOUT_SECONDS}s"
        )
    except Exception as e:
        logger.exception("ReportLab failed to render PDF")
        raise PDFGenerationError(f"PDF engine error: {str(e)}")

    size_kb = len(pdf_bytes) / 1024
    logger.info(
        f"PDF generated successfully | quotation={data.quotation_number} | size={size_kb:.1f}KB"
    )

    return pdf_bytes
