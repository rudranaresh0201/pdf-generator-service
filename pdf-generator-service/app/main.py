"""
Application entry point.

This file:
  1. Creates the FastAPI app
  2. Registers middleware (CORS, correlation IDs, error handlers)
  3. Mounts routers
  4. Exposes the health check endpoint
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.config import settings
from app.routers import pdf
from app.utils.correlation import CorrelationIdMiddleware
from app.utils.exceptions import PDFServiceException
from app.utils.limiter import limiter
from app.utils.logger import setup_logging
from app.utils.response import error

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION} [{settings.ENV}]")
    yield
    logger.info(f"Shutting down {settings.APP_NAME}")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Standalone microservice for generating quotation PDFs. "
        "Accepts structured quotation data, returns a print-ready PDF file."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# ── Rate limiter ────────────────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ── Middleware (LIFO: last added = outermost = runs first) ──────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(CorrelationIdMiddleware)


# ── Global error handlers ───────────────────────────────────────────────────────
@app.exception_handler(PDFServiceException)
async def pdf_service_exception_handler(request: Request, exc: PDFServiceException):
    logger.warning(
        f"PDFServiceException | code={exc.error_code} | {exc.message} | path={request.url.path}"
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error(message=exc.message, error_code=exc.error_code),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception(f"Unhandled exception | path={request.url.path}")
    return JSONResponse(
        status_code=500,
        content=error(
            message="An unexpected error occurred. Please try again.",
            error_code="INTERNAL_SERVER_ERROR",
        ),
    )


# ── Routers ─────────────────────────────────────────────────────────────────────
app.include_router(pdf.router)


# ── Health check ────────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"], summary="Health check")
async def health_check():
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENV,
    }
