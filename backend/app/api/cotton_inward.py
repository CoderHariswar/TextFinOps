"""
Cotton Inward API Routes
CRUD operations and reconciliation endpoints for cotton procurement.
"""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_session
from app.models.cotton_inward import CottonInward, InwardStatus
from app.schemas.cotton_inward import (
    CottonInwardCreate,
    CottonInwardListResponse,
    CottonInwardResponse,
    CottonInwardUpdate,
    ReconciliationRequest,
    ReconciliationResult,
)
from app.services.reconciliation import calculate_reconciliation

router = APIRouter(prefix="/cotton-inwards", tags=["Cotton Inwards"])


@router.get("", response_model=CottonInwardListResponse)
async def list_cotton_inwards(
    session: Annotated[AsyncSession, Depends(get_session)],
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status_filter: InwardStatus | None = None,
    search: str | None = None,
):
    """List all cotton inward records with pagination and filtering."""
    # Base query
    query = select(CottonInward)
    count_query = select(func.count()).select_from(CottonInward)
    
    # Apply filters
    if status_filter:
        query = query.where(CottonInward.status == status_filter)
        count_query = count_query.where(CottonInward.status == status_filter)
    
    if search:
        search_filter = (
            CottonInward.ginner_name.ilike(f"%{search}%") |
            CottonInward.invoice_no.ilike(f"%{search}%") |
            CottonInward.truck_no.ilike(f"%{search}%")
        )
        query = query.where(search_filter)
        count_query = count_query.where(search_filter)
    
    # Get total count
    total = await session.scalar(count_query) or 0
    
    # Apply pagination
    offset = (page - 1) * page_size
    query = query.order_by(CottonInward.created_at.desc()).offset(offset).limit(page_size)
    
    result = await session.execute(query)
    items = result.scalars().all()
    
    total_pages = (total + page_size - 1) // page_size
    
    return CottonInwardListResponse(
        items=[CottonInwardResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=CottonInwardResponse, status_code=status.HTTP_201_CREATED)
async def create_cotton_inward(
    data: CottonInwardCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Create a new cotton inward record."""
    inward = CottonInward(
        **data.model_dump(),
        status=InwardStatus.PENDING,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow(),
    )
    session.add(inward)
    await session.flush()
    await session.refresh(inward)
    return CottonInwardResponse.model_validate(inward)


@router.get("/{inward_id}", response_model=CottonInwardResponse)
async def get_cotton_inward(
    inward_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Get a single cotton inward record by ID."""
    query = (
        select(CottonInward)
        .where(CottonInward.id == inward_id)
        .options(selectinload(CottonInward.documents))
    )
    result = await session.execute(query)
    inward = result.scalar_one_or_none()
    
    if not inward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cotton inward with ID {inward_id} not found",
        )
    
    return CottonInwardResponse.model_validate(inward)


@router.patch("/{inward_id}", response_model=CottonInwardResponse)
async def update_cotton_inward(
    inward_id: int,
    data: CottonInwardUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Update a cotton inward record."""
    query = select(CottonInward).where(CottonInward.id == inward_id)
    result = await session.execute(query)
    inward = result.scalar_one_or_none()
    
    if not inward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cotton inward with ID {inward_id} not found",
        )
    
    # Update fields
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(inward, field, value)
    
    inward.updated_at = datetime.utcnow()
    
    # If received weight is updated, recalculate reconciliation
    if "total_weight_received" in update_data and inward.total_weight_received:
        result = calculate_reconciliation(
            invoiced_weight=inward.total_weight_invoiced,
            received_weight=inward.total_weight_received,
            candy_rate=inward.candy_rate,
        )
        inward.shortage_kg = result.shortage_kg
        inward.shortage_percent = result.shortage_percent
        inward.allowable_loss_kg = result.allowable_loss_kg
        inward.debit_qty_kg = result.debit_qty_kg
        inward.debit_amount = result.debit_amount
        inward.status = result.status
    
    await session.flush()
    await session.refresh(inward)
    return CottonInwardResponse.model_validate(inward)


@router.delete("/{inward_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cotton_inward(
    inward_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """Delete a cotton inward record."""
    query = select(CottonInward).where(CottonInward.id == inward_id)
    result = await session.execute(query)
    inward = result.scalar_one_or_none()
    
    if not inward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cotton inward with ID {inward_id} not found",
        )
    
    await session.delete(inward)


@router.post("/{inward_id}/reconcile", response_model=ReconciliationResult)
async def reconcile_inward(
    inward_id: int,
    data: ReconciliationRequest,
    session: Annotated[AsyncSession, Depends(get_session)],
):
    """
    Manually trigger reconciliation with provided received weight.
    This recalculates shortage and determines if a debit note is required.
    """
    query = select(CottonInward).where(CottonInward.id == inward_id)
    result = await session.execute(query)
    inward = result.scalar_one_or_none()
    
    if not inward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cotton inward with ID {inward_id} not found",
        )
    
    # Calculate reconciliation
    reconciliation = calculate_reconciliation(
        invoiced_weight=inward.total_weight_invoiced,
        received_weight=data.total_weight_received,
        candy_rate=inward.candy_rate,
    )
    
    # Update the record
    inward.total_weight_received = data.total_weight_received
    inward.shortage_kg = reconciliation.shortage_kg
    inward.shortage_percent = reconciliation.shortage_percent
    inward.allowable_loss_kg = reconciliation.allowable_loss_kg
    inward.debit_qty_kg = reconciliation.debit_qty_kg
    inward.debit_amount = reconciliation.debit_amount
    inward.status = reconciliation.status
    inward.updated_at = datetime.utcnow()
    
    await session.flush()
    
    return reconciliation
