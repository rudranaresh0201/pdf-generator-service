"""
Custom exception hierarchy.
Raising a PDFGenerationError anywhere in the service layer
gets caught by the global handler in main.py and turned into
a clean JSON error response — no stack traces leaked to clients.
"""


class PDFServiceException(Exception):
    """Base exception for this microservice."""
    def __init__(self, message: str, error_code: str, status_code: int = 500):
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        super().__init__(message)


class PDFGenerationError(PDFServiceException):
    """Raised when the PDF engine fails to produce a file."""
    def __init__(self, message: str = "Failed to generate PDF"):
        super().__init__(message, error_code="PDF_GENERATION_FAILED", status_code=500)


class ValidationError(PDFServiceException):
    """Raised for business-rule validation failures beyond Pydantic."""
    def __init__(self, message: str):
        super().__init__(message, error_code="VALIDATION_ERROR", status_code=422)
