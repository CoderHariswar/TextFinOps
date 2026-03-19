"""
Pydantic V2 schemas for Document API validation.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.document import DocumentType


class DocumentCreate(BaseModel):
    """Schema for creating a document record (internal use)."""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    cotton_inward_id: int
    document_type: DocumentType
    file_path: str
    original_filename: str
    mime_type: str
    file_size_bytes: int | None = None


class DocumentUploadResponse(BaseModel):
    """Response after successful file upload."""
    id: int
    document_type: DocumentType
    original_filename: str
    message: str = "File uploaded successfully. OCR processing started."
    task_id: str | None = None  # Celery task ID for status tracking


class DocumentResponse(BaseModel):
    """Schema for document API response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    cotton_inward_id: int
    document_type: DocumentType
    original_filename: str
    mime_type: str
    file_size_bytes: int | None
    is_processed: bool
    ocr_confidence: float | None
    ocr_parsed_json: dict[str, Any] | None
    processing_error: str | None
    created_at: datetime
    processed_at: datetime | None


class DocumentListResponse(BaseModel):
    """List of documents for a cotton inward."""
    items: list[DocumentResponse]
    total: int


class OCRStatusResponse(BaseModel):
    """Response for OCR processing status check."""
    document_id: int
    is_processed: bool
    ocr_confidence: float | None = None
    error: str | None = None
    message: str


class InvoiceOCRResult(BaseModel):
    """Structured result from invoice OCR parsing."""
    ginner_name: str | None = None
    invoice_no: str | None = None
    invoice_date: str | None = None  # Will be parsed to date
    total_weight_kg: float | None = None
    candy_rate: float | None = None
    bale_numbers: list[str] = Field(default_factory=list)
    micronaire_value: float | None = None
    raw_text: str = ""
    confidence: float = 0.0


class WeighbridgeOCRResult(BaseModel):
    """Structured result from weighbridge slip OCR parsing."""
    truck_no: str | None = None
    gross_weight_kg: float | None = None
    tare_weight_kg: float | None = None
    net_weight_kg: float | None = None
    weighment_date: str | None = None
    raw_text: str = ""
    confidence: float = 0.0
