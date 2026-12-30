"""Stock changes. Every change goes through record_movement()."""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Stock, StockMovement


@transaction.atomic
def record_movement(stock_id, movement_type, quantity, user, reference="", note=""):
    """Change the stock and save the movement record, both or neither.

    quantity is positive for stock in and stock out, and signed for adjustments.
    select_for_update locks the stock row, so two admins cannot change it at the same time.
    """
    stock = Stock.objects.select_for_update().get(pk=stock_id)

    if movement_type == StockMovement.Type.IN:
        if quantity <= 0:
            raise ValidationError("Enter a quantity greater than 0.")
        change = quantity
    elif movement_type == StockMovement.Type.OUT:
        if quantity <= 0:
            raise ValidationError("Enter a quantity greater than 0.")
        change = -quantity
    else:
        if quantity == 0:
            raise ValidationError("An adjustment cannot be 0.")
        change = quantity

    new_quantity = stock.quantity + change
    if new_quantity < stock.reserved_quantity:
        free = max(stock.quantity - stock.reserved_quantity, 0)
        raise ValidationError(
            f"This change would take stock below the amount reserved for orders. "
            f"Free stock is {free}."
        )

    stock.quantity = new_quantity
    stock.save(update_fields=["quantity", "updated_at"])
    return StockMovement.objects.create(
        stock=stock, movement_type=movement_type, quantity=change,
        balance_after=new_quantity, reference=reference.strip()[:60],
        note=note.strip()[:255], created_by=user,
    )
