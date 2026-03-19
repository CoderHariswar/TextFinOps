"""
CottonInward SQLModel - Core business entity for cotton procurement tracking.
"""

from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlmodel import Column, Field, Relationship, SQLModel
from sqlalchemy import Numeric, Text

if TYPE_CHECKING:
    from app.models.document import Document


class InwardStatus(str, Enum):
    """Status enum for cotton inward processing pipeline."""
    PENDING = "pending"           # Awaiting OCR processing
    PROCESSING = "processing"     # OCR in progress
    MATCHED = "matched"           # Shortage <= 0.5% (allowable)
    SHORTAGE = "shortage"         # Shortage > 0.5% - Debit Note Required
    ERROR = "error"               # OCR/Processing failed


class CottonInwardBase(SQLModel):
    """Base model with shared fields."""
    ginner_name: str = Field(max_length=255, description="Name of the cotton supplier/ginner")
    invoice_no: str = Field(max_length=100, index=True, description="Supplier invoice number")
    truck_no: str = Field(max_length=50, description="Vehicle registration number")
    invoice_date: date = Field(description="Date on the supplier invoice")
    
    # Weight measurements (in kg)
    total_weight_invoiced: Decimal = Field(
        sa_column=Column(Numeric(12, 3)),
        description="Total weight as per supplier invoice (kg)"
    )
    total_weight_received: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(12, 3)),
        description="Total weight as per mill weighbridge (kg)"
    )
    
    # Pricing
    candy_rate: Decimal = Field(
        sa_column=Column(Numeric(12, 2)),
        description="Rate per Candy (356 kg) in INR"
    )
    
    # Cotton details
    bale_count: int | None = Field(default=None, description="Number of cotton bales")
    micronaire_value: float | None = Field(default=None, description="Micronaire (Mic) value for fiber fineness")
    
    # Reconciliation results (calculated fields)
    shortage_kg: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(12, 3)),
        description="Invoiced - Received weight (kg)"
    )
    shortage_percent: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(6, 4)),
        description="Shortage as percentage of invoiced weight"
    )
    allowable_loss_kg: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(12, 3)),
        description="0.5% of invoiced weight (kg)"
    )
    debit_qty_kg: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(12, 3)),
        description="Shortage beyond allowable loss (kg)"
    )
    debit_amount: Decimal | None = Field(
        default=None,
        sa_column=Column(Numeric(14, 2)),
        description="Debit note amount in INR"
    )
    
    # Status
    status: InwardStatus = Field(
        default=InwardStatus.PENDING,
        description="Current processing status"
    )
    
    # Notes
    remarks: str | None = Field(
        default=None,
        sa_column=Column(Text),
        description="Additional notes or comments"
    )


class CottonInward(CottonInwardBase, table=True):
    """Cotton Inward database table model."""
    __tablename__ = "cotton_inwards"
    
    id: int | None = Field(default=None, primary_key=True)
    
    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    documents: list["Document"] = Relationship(back_populates="cotton_inward")
    
    def __repr__(self) -> str:
        return f"<CottonInward(id={self.id}, invoice={self.invoice_no}, status={self.status})>"
