"""
Document SQLModel - Stores uploaded files (invoices, weighbridge slips).
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

from sqlmodel import Column, Field, Relationship, SQLModel
from sqlalchemy import JSON, Text

if TYPE_CHECKING:
    from app.models.cotton_inward import CottonInward


class DocumentType(str, Enum):
    """Type of uploaded document."""
    INVOICE = "invoice"               # Supplier invoice PDF
    WEIGHBRIDGE = "weighbridge"       # Mill weighbridge slip (image/PDF)


class DocumentBase(SQLModel):
    """Base model with shared fields."""
    document_type: DocumentType = Field(description="Type of document")
    file_path: str = Field(max_length=500, description="Path to stored file")
    original_filename: str = Field(max_length=255, description="Original uploaded filename")
    mime_type: str = Field(max_length=100, description="MIME type of the file")
    file_size_bytes: int | None = Field(default=None, description="File size in bytes")


class Document(DocumentBase, table=True):
    """Document database table model."""
    __tablename__ = "documents"
    
    id: int | None = Field(default=None, primary_key=True)
    
    # Foreign key to CottonInward
    cotton_inward_id: int = Field(foreign_key="cotton_inwards.id", index=True)
    
    # OCR results
    ocr_raw_text: str | None = Field(
        default=None,
        sa_column=Column(Text),
        description="Raw text extracted by OCR"
    )
    ocr_parsed_json: dict[str, Any] | None = Field(
        default=None,
        sa_column=Column(JSON),
        description="Structured data parsed from OCR text"
    )
    ocr_confidence: float | None = Field(
        default=None,
        description="Average OCR confidence score (0-1)"
    )
    
    # Processing status
    is_processed: bool = Field(default=False, description="Whether OCR processing is complete")
    processing_error: str | None = Field(
        default=None,
        sa_column=Column(Text),
        description="Error message if processing failed"
    )
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: datetime | None = Field(default=None, description="When OCR processing completed")
    
    # Relationships
    cotton_inward: "CottonInward" = Relationship(back_populates="documents")
    
    def __repr__(self) -> str:
        return f"<Document(id={self.id}, type={self.document_type}, processed={self.is_processed})>"
