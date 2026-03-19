"""
API Router - Combines all route modules.
"""

from fastapi import APIRouter

from app.api.cotton_inward import router as cotton_inward_router
from app.api.documents import router as documents_router

api_router = APIRouter(prefix="/api/v1")

# Include routers
api_router.include_router(cotton_inward_router)
api_router.include_router(documents_router)
