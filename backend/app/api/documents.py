"""
Document API Routes
File upload and OCR status endpoints.
"""

import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_session
from app.models.cotton_inward import CottonInward, InwardStatus
from app.models.document import Document, DocumentType
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentUploadResponse,
    OCRStatusResponse,
)

router = APIRouter(prefix="/documents", tags=["Documents"])


def get_upload_path(filename: str, document_type: DocumentType) -> str:
    """Generate unique file path for upload."""
    ext = Path(filename).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    subdir = document_type.value
    return os.path.join(settings.upload_dir, subdir, unique_name)


def validate_file(file: UploadFile) -> None:
    """Validate uploaded file."""
    # Check file extension
    ext = Path(file.filename or "").suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type .{ext} not allowed. Allowed: {settings.allowed_extensions}",
        )
    
    # Check content type
    allowed_mimes = [
        "application/pdf",
        "image/png",
        "image/jpeg",
        "image/jpg",
    ]
    if file.content_type not in allowed_mimes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Content type {file.content_type} not allowed.",
        )


@router.post("/upload", response_model=DocumentUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    session: Annotated[AsyncSession, Depends(get_session)],
    file: UploadFile = File(...),
    cotton_inward_id: int = Form(...),
    document_type: DocumentType = Form(...),
):
    """
    Upload a document (invoice or weighbridge slip) for OCR processing.
    Triggers async Celery task for OCR extraction.
    """
    # Validate file
    validate_file(file)
    
    # Check if cotton inward exists
    query = select(CottonInward).where(CottonInward.id == cotton_inward_id)
    result = await session.execute(query)
    inward = result.scalar_one_or_none()
    
    if not inward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cotton inward with ID {cotton_inward_id} not found",
        )
    
    # Generate file path
    file_path = get_upload_path(file.filename or "document.pdf", document_type)
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    # Save file
    content = await file.read()
    file_size = len(content)
    
    # Check file size
    max_size = settings.max_upload_size_mb * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds {settings.max_upload_size_mb}MB limit",
        )
    
    with open(file_path, "wb") as f:
        f.write(content)
    
    # Create document record
    document = Document(
        cotton_inward_id=cotton_inward_id,
        document_type=document_type,
        file_path=file_path,
        original_filename=file.filename or "document",
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=file_size,
        is_processed=False,
        created_at=datetime.utcnow(),
    )
    session.add(document)
    
    # Update inward status to processing
    inward.status = InwardStatus.PROCESSING
    inward.updated_at = datetime.utcnow()
    
    await session.flush()
    await session.refresh(document)
    
    # Trigger Celery task for OCR processing
    task_id = None
    try:
        from app.celery.tasks import process_document
        task = process_document.delay(document.id)
        task_id = task.id
    except Exception as e:
        # Log error but don't fail the upload
        print(f"Failed to queue OCR task: {e}")
    
    return DocumentUploadResponse(
        id=document.id,
        document_type=document.document_type,
        original_filename=document.original_filename,
        message="File uploaded successfully. OCR processing started.",
        task_id=task_id,
    )


@router.get("/inward/{cotton_inward_id}", response_model=DocumentListResponse)
async def list_documents_for_inward(
    cotton_inward_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """List all documents associated with a cotton inward."""
    query = (
        select(Document)
        .where(Document.cotton_inward_id == cotton_inward_id)
        .order_by(Document.created_at.desc())
    )
    result = await session.execute(query)
    documents = result.scalars().all()
    
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(doc) for doc in documents],
        total=len(documents),
    )


@router.get("/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Get a single document by ID."""
    query = select(Document).where(Document.id == document_id)
    result = await session.execute(query)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID {document_id} not found",
        )
    
    return DocumentResponse.model_validate(document)


@router.get("/{document_id}/status", response_model=OCRStatusResponse)
async def get_ocr_status(
    document_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Check OCR processing status for a document."""
    query = select(Document).where(Document.id == document_id)
    result = await session.execute(query)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID {document_id} not found",
        )
    
    if document.processing_error:
        message = f"Processing failed: {document.processing_error}"
    elif document.is_processed:
        message = "OCR processing completed successfully"
    else:
        message = "OCR processing in progress..."
    
    return OCRStatusResponse(
        document_id=document.id,
        is_processed=document.is_processed,
        ocr_confidence=document.ocr_confidence,
        error=document.processing_error,
        message=message,
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Delete a document and its file."""
    query = select(Document).where(Document.id == document_id)
    result = await session.execute(query)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID {document_id} not found",
        )
    
    # Delete file from disk
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    await session.delete(document)


@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Download a document file."""
    from fastapi.responses import FileResponse
    
    query = select(Document).where(Document.id == document_id)
    result = await session.execute(query)
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with ID {document_id} not found",
        )
    
    if not os.path.exists(document.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found on disk",
        )
    
    return FileResponse(
        path=document.file_path,
        filename=document.original_filename,
        media_type=document.mime_type,
    )
