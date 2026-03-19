"""
Celery Application Configuration
"""

from celery import Celery

from app.config import settings

celery_app = Celery(
    "texfinops",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.celery.tasks"],
)

# Celery configuration
celery_app.conf.update(
    # Task settings
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    
    # Task execution
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=600,  # 10 minutes max per task
    task_soft_time_limit=540,  # Soft limit at 9 minutes
    
    # Result backend
    result_expires=3600,  # Results expire after 1 hour
    
    # Worker settings
    worker_prefetch_multiplier=1,
    worker_concurrency=2,
    
    # Task routes
    task_routes={
        "app.celery.tasks.process_document": {"queue": "ocr"},
        "app.celery.tasks.process_cotton_invoice": {"queue": "ocr"},
    },
    
    # Default queue
    task_default_queue="default",
)
