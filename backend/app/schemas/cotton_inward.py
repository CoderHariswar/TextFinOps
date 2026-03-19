"""
Pydantic V2 schemas for CottonInward API validation.
"""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.models.cotton_inward import InwardStatus


class CottonInwardCreate(BaseModel):
    """Schema for creating a new cotton inward record."""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    ginner_name: str = Field(..., min_length=1, max_length=255)
    invoice_no: str = Field(..., min_length=1, max_length=100)
    truck_no: str = Field(..., min_length=1, max_length=50)
    invoice_date: date
    total_weight_invoiced: Decimal = Field(..., gt=0, decimal_places=3)
    candy_rate: Decimal = Field(..., gt=0, decimal_places=2)
    bale_count: int | None = Field(default=None, ge=1)
    micronaire_value: float | None = Field(default=None, ge=0, le=10)
    remarks: str | None = None


class CottonInwardUpdate(BaseModel):
    """Schema for updating an existing cotton inward record."""
    model_config = ConfigDict(str_strip_whitespace=True)
    
    ginner_name: str | None = Field(default=None, min_length=1, max_length=255)
    invoice_no: str | None = Field(default=None, min_length=1, max_length=100)
    truck_no: str | None = Field(default=None, min_length=1, max_length=50)
    invoice_date: date | None = None
    total_weight_invoiced: Decimal | None = Field(default=None, gt=0, decimal_places=3)
    total_weight_received: Decimal | None = Field(default=None, gt=0, decimal_places=3)
    candy_rate: Decimal | None = Field(default=None, gt=0, decimal_places=2)
    bale_count: int | None = Field(default=None, ge=1)
    micronaire_value: float | None = Field(default=None, ge=0, le=10)
    remarks: str | None = None
    status: InwardStatus | None = None


class CottonInwardResponse(BaseModel):
    """Schema for cotton inward API response."""
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    ginner_name: str
    invoice_no: str
    truck_no: str
    invoice_date: date
    total_weight_invoiced: Decimal
    total_weight_received: Decimal | None
    candy_rate: Decimal
    bale_count: int | None
    micronaire_value: float | None
    shortage_kg: Decimal | None
    shortage_percent: Decimal | None
    allowable_loss_kg: Decimal | None
    debit_qty_kg: Decimal | None
    debit_amount: Decimal | None
    status: InwardStatus
    remarks: str | None
    created_at: datetime
    updated_at: datetime
    
    @computed_field
    @property
    def is_debit_required(self) -> bool:
        """Whether a debit note needs to be generated."""
        return self.status == InwardStatus.SHORTAGE
    
    @computed_field
    @property
    def rate_per_kg(self) -> Decimal | None:
        """Calculate rate per kg from candy rate."""
        if self.candy_rate:
            return self.candy_rate / Decimal("356")
        return None


class CottonInwardListResponse(BaseModel):
    """Paginated list response for cotton inwards."""
    items: list[CottonInwardResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ReconciliationRequest(BaseModel):
    """Request schema for manual reconciliation."""
    total_weight_received: Decimal = Field(..., gt=0, decimal_places=3)


class ReconciliationResult(BaseModel):
    """Result of reconciliation calculation."""
    shortage_kg: Decimal
    shortage_percent: Decimal
    allowable_loss_kg: Decimal
    debit_qty_kg: Decimal
    debit_amount: Decimal
    status: InwardStatus
    is_debit_required: bool
