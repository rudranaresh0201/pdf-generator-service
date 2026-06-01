# PDF Generator Service
**Project:** Amplex | **Team:** 4seer Technologies

Standalone FastAPI microservice for generating quotation PDFs.

---

## Quickstart

```bash
# 1. Clone and enter the project
git clone <repo-url>
cd pdf-generator-service

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment
cp .env.example .env            # edit .env if needed

# 5. Run the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Server is live at **http://localhost:8000**
Swagger docs at **http://localhost:8000/docs**

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check — returns service status |
| GET | `/docs` | Interactive Swagger UI |
| POST | `/api/v1/generate-pdf` | Generate quotation PDF → returns PDF file |
| POST | `/api/v1/validate` | Validate quotation data, return computed totals |

---

## Request Example

```bash
curl -X POST http://localhost:8000/api/v1/generate-pdf \
  -H "Content-Type: application/json" \
  -d '{
    "quotation_number": "QT-2024-001",
    "client_name": "Amplex Technologies Pvt Ltd",
    "client_email": "contact@amplex.in",
    "valid_until": "2024-12-31",
    "currency": "INR",
    "items": [
      {"description": "Web Development – 40 hrs", "quantity": 40, "unit_price": 1500},
      {"description": "UI/UX Design", "quantity": 1, "unit_price": 25000}
    ],
    "notes": "Payment due within 30 days."
  }' \
  --output quotation.pdf
```

---

## Project Structure

```
app/
├── main.py           ← FastAPI app, middleware, error handlers, health check
├── config.py         ← All settings loaded from .env
├── routers/
│   └── pdf.py        ← HTTP endpoints (routes only, no logic)
├── schemas/
│   └── quotation.py  ← Pydantic models = API contract
├── services/
│   └── pdf_service.py← Business logic: ReportLab PDF generation
└── utils/
    ├── correlation.py ← Correlation ID middleware and logging filter
    ├── exceptions.py  ← Custom exception hierarchy
    ├── limiter.py     ← Rate limiter configuration
    ├── logger.py      ← Structured logging setup
    └── response.py    ← Standard success/error response shapes
tests/
├── test_health.py
├── test_schemas.py
└── test_validate_endpoint.py
```

---

## Running Tests

```bash
pytest tests/ -v
```

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| ENV | development | development / staging / production |
| LOG_LEVEL | DEBUG | DEBUG in dev, INFO in prod |
| PORT | 8000 | Server port |
| PDF_TEMP_DIR | /tmp/pdfs | Temp dir for PDF operations |
| MAX_PDF_SIZE_MB | 10 | Max allowed PDF size |
| ALLOWED_ORIGINS | localhost:3000 | CORS allowed origins (comma-separated) |
