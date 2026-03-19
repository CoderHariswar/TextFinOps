"""
Celery Tasks for OCR Processing
"""

from datetime import datetime
from decimal import Decimal

from celery import shared_task
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.celery.celery_app import celery_app
from app.config import settings
from app.models.cotton_inward import CottonInward, InwardStatus
from app.models.document import Document, DocumentType
from app.services.langchain_parser import langchain_parser
from app.services.ocr_service import ocr_service
from app.services.reconciliation import calculate_reconciliation

# Create sync engine for Celery tasks (Celery doesn't support async natively)
sync_engine = create_engine(
    settings.database_url.replace("+asyncpg", "+psycopg2"),
    pool_pre_ping=True,
)


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def process_document(self, document_id: int) -> dict:
    """
    Process a document with OCR and update the database.
    
    This task:
    1. Fetches the document from database
    2. Runs PaddleOCR to extract text
    3. Uses LangChain to parse structured data
    4. Updates the document and associated cotton inward record
    5. If both invoice and weighbridge exist, runs reconciliation
    
    Args:
        document_id: ID of the Document to process
        
    Returns:
        Dict with processing results
    """
    try:
        with Session(sync_engine) as session:
            # Fetch document
            document = session.get(Document, document_id)
            if not document:
                return {"error": f"Document {document_id} not found"}
            
            # Fetch associated cotton inward
            inward = session.get(CottonInward, document.cotton_inward_id)
            if not inward:
                return {"error": f"Cotton inward {document.cotton_inward_id} not found"}
            
            try:
                # Step 1: Extract text using PaddleOCR
                raw_text, confidence = ocr_service.extract_text(document.file_path)
                
                document.ocr_raw_text = raw_text
                document.ocr_confidence = confidence
                
                # Step 2: Parse with LangChain based on document type
                if document.document_type == DocumentType.INVOICE:
                    parsed_data = langchain_parser.parse_invoice(raw_text)
                    document.ocr_parsed_json = parsed_data.model_dump()
                    
                    # Update cotton inward with extracted data
                    if parsed_data.ginner_name and not inward.ginner_name:
                        inward.ginner_name = parsed_data.ginner_name
                    if parsed_data.invoice_no and not inward.invoice_no:
                        inward.invoice_no = parsed_data.invoice_no
                    if parsed_data.total_weight_kg:
                        inward.total_weight_invoiced = Decimal(str(parsed_data.total_weight_kg))
                    if parsed_data.candy_rate:
                        inward.candy_rate = Decimal(str(parsed_data.candy_rate))
                    if parsed_data.bale_count:
                        inward.bale_count = parsed_data.bale_count
                    if parsed_data.micronaire_value:
                        inward.micronaire_value = parsed_data.micronaire_value
                    
                elif document.document_type == DocumentType.WEIGHBRIDGE:
                    parsed_data = langchain_parser.parse_weighbridge(raw_text)
                    document.ocr_parsed_json = parsed_data.model_dump()
                    
                    # Update cotton inward with received weight
                    if parsed_data.net_weight_kg:
                        inward.total_weight_received = Decimal(str(parsed_data.net_weight_kg))
                    if parsed_data.truck_no and not inward.truck_no:
                        inward.truck_no = parsed_data.truck_no
                
                # Mark document as processed
                document.is_processed = True
                document.processed_at = datetime.utcnow()
                
                # Step 3: Check if we can run reconciliation
                # (need both invoiced and received weight)
                if inward.total_weight_invoiced and inward.total_weight_received and inward.candy_rate:
                    reconciliation = calculate_reconciliation(
                        invoiced_weight=inward.total_weight_invoiced,
                        received_weight=inward.total_weight_received,
                        candy_rate=inward.candy_rate,
                    )
                    
                    inward.shortage_kg = reconciliation.shortage_kg
                    inward.shortage_percent = reconciliation.shortage_percent
                    inward.allowable_loss_kg = reconciliation.allowable_loss_kg
                    inward.debit_qty_kg = reconciliation.debit_qty_kg
                    inward.debit_amount = reconciliation.debit_amount
                    inward.status = reconciliation.status
                else:
                    # Still processing, waiting for more documents
                    inward.status = InwardStatus.PROCESSING
                
                inward.updated_at = datetime.utcnow()
                session.commit()
                
                return {
                    "success": True,
                    "document_id": document_id,
                    "confidence": confidence,
                    "status": inward.status.value,
                }
                
            except Exception as e:
                # Mark document as failed
                document.processing_error = str(e)
                document.is_processed = True
                document.processed_at = datetime.utcnow()
                inward.status = InwardStatus.ERROR
                inward.updated_at = datetime.utcnow()
                session.commit()
                
                raise self.retry(exc=e)
                
    except Exception as e:
        return {"error": str(e)}


@celery_app.task(bind=True, max_retries=3)
def process_cotton_invoice(self, file_id: int) -> dict:
    """
    Legacy task name for backward compatibility.
    Redirects to process_document.
    """
    return process_document(file_id)


@celery_app.task
def cleanup_old_uploads(days: int = 30) -> dict:
    """
    Cleanup task to remove old uploaded files.
    
    Args:
        days: Delete files older than this many days
        
    Returns:
        Dict with cleanup results
    """
    import os
    from datetime import timedelta
    
    cutoff = datetime.utcnow() - timedelta(days=days)
    deleted_count = 0
    
    with Session(sync_engine) as session:
        # Find old processed documents
        from sqlalchemy import select
        query = select(Document).where(
            Document.is_processed == True,
            Document.processed_at < cutoff,
        )
        documents = session.execute(query).scalars().all()
        
        for doc in documents:
            if os.path.exists(doc.file_path):
                try:
                    os.remove(doc.file_path)
                    deleted_count += 1
                except Exception:
                    pass
    
    return {"deleted_files": deleted_count}
