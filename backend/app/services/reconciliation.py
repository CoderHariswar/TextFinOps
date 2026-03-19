"""
Reconciliation Service
Core business logic for calculating shortage and debit notes.
"""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from app.config import settings
from app.models.cotton_inward import InwardStatus


@dataclass
class ReconciliationResult:
    """Result of reconciliation calculation."""
    shortage_kg: Decimal
    shortage_percent: Decimal
    allowable_loss_kg: Decimal
    debit_qty_kg: Decimal
    debit_amount: Decimal
    status: InwardStatus
    is_debit_required: bool


# Constants from settings
ALLOWABLE_MOISTURE_LOSS_PERCENT = Decimal(str(settings.allowable_moisture_loss_percent))
KG_PER_CANDY = Decimal(str(settings.kg_per_candy))


def calculate_reconciliation(
    invoiced_weight: Decimal,
    received_weight: Decimal,
    candy_rate: Decimal,
) -> ReconciliationResult:
    """
    Calculate reconciliation between invoiced and received weight.
    
    Business Logic:
    1. Calculate shortage = invoiced - received
    2. Calculate allowable loss = invoiced * 0.5%
    3. If shortage > allowable loss:
       - Debit qty = shortage - allowable loss
       - Debit amount = debit qty * (candy rate / 356)
       - Status = SHORTAGE (debit note required)
    4. Otherwise:
       - Status = MATCHED (within tolerance)
    
    Args:
        invoiced_weight: Weight as per supplier invoice (kg)
        received_weight: Weight as per mill weighbridge (kg)
        candy_rate: Rate per Candy (356 kg) in INR
    
    Returns:
        ReconciliationResult with all calculated values
    """
    # Ensure we're working with Decimal for precision
    invoiced = Decimal(str(invoiced_weight))
    received = Decimal(str(received_weight))
    rate = Decimal(str(candy_rate))
    
    # Step 1: Calculate shortage
    shortage_kg = invoiced - received
    
    # Handle edge case where received > invoiced (excess delivery)
    if shortage_kg < 0:
        # No shortage, excess delivery
        return ReconciliationResult(
            shortage_kg=shortage_kg,
            shortage_percent=(shortage_kg / invoiced * Decimal("100")).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            ),
            allowable_loss_kg=Decimal("0"),
            debit_qty_kg=Decimal("0"),
            debit_amount=Decimal("0"),
            status=InwardStatus.MATCHED,
            is_debit_required=False,
        )
    
    # Step 2: Calculate shortage percentage
    shortage_percent = (shortage_kg / invoiced * Decimal("100")).quantize(
        Decimal("0.0001"), rounding=ROUND_HALF_UP
    )
    
    # Step 3: Calculate allowable loss (0.5% of invoiced weight)
    allowable_loss_kg = (invoiced * ALLOWABLE_MOISTURE_LOSS_PERCENT).quantize(
        Decimal("0.001"), rounding=ROUND_HALF_UP
    )
    
    # Step 4: Determine if debit note is required
    if shortage_kg > allowable_loss_kg:
        # Shortage exceeds allowable limit
        debit_qty_kg = (shortage_kg - allowable_loss_kg).quantize(
            Decimal("0.001"), rounding=ROUND_HALF_UP
        )
        
        # Calculate rate per kg from candy rate
        rate_per_kg = rate / KG_PER_CANDY
        
        # Calculate debit amount
        debit_amount = (debit_qty_kg * rate_per_kg).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        
        status = InwardStatus.SHORTAGE
        is_debit_required = True
    else:
        # Shortage within allowable limit
        debit_qty_kg = Decimal("0")
        debit_amount = Decimal("0")
        status = InwardStatus.MATCHED
        is_debit_required = False
    
    return ReconciliationResult(
        shortage_kg=shortage_kg.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP),
        shortage_percent=shortage_percent,
        allowable_loss_kg=allowable_loss_kg,
        debit_qty_kg=debit_qty_kg,
        debit_amount=debit_amount,
        status=status,
        is_debit_required=is_debit_required,
    )


def format_debit_note_summary(
    ginner_name: str,
    invoice_no: str,
    truck_no: str,
    invoiced_kg: Decimal,
    received_kg: Decimal,
    debit_qty_kg: Decimal,
    debit_amount: Decimal,
) -> str:
    """
    Generate a human-readable debit note summary.
    
    Args:
        Various transaction details
        
    Returns:
        Formatted debit note summary string
    """
    return f"""
DEBIT NOTE SUMMARY
==================
Supplier: {ginner_name}
Invoice No: {invoice_no}
Truck No: {truck_no}

Weight Details:
  Invoiced Weight: {invoiced_kg:,.3f} kg
  Received Weight: {received_kg:,.3f} kg
  Shortage: {invoiced_kg - received_kg:,.3f} kg
  Allowable Loss (0.5%): {invoiced_kg * Decimal("0.005"):,.3f} kg

Debit Calculation:
  Debit Quantity: {debit_qty_kg:,.3f} kg
  Debit Amount: ₹{debit_amount:,.2f}
==================
    """.strip()
