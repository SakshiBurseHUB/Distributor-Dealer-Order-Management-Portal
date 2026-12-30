"""Cancel and withdraw orders. Status rules come from rules.py."""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Order, OrderStatus
from .rules import can_move
from .services import change_order_status


@transaction.atomic
def cancel_order(order_id, user, reason=""):
    """Cancel an order. Allowed only before approval, so no stock has been reserved yet."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if not can_move(order.status, OrderStatus.CANCELLED):
        raise ValidationError("This order can no longer be cancelled, because it has been approved.")
    return change_order_status(order.pk, OrderStatus.CANCELLED, user,
                               reason.strip() or "Cancelled")


@transaction.atomic
def withdraw_order(order_id, user):
    """Take an order back from 'Pending approval' to 'Draft', so the buyer can change it."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != OrderStatus.PENDING_APPROVAL:
        raise ValidationError("Only an order waiting for approval can be withdrawn.")
    return change_order_status(order.pk, OrderStatus.DRAFT, user,
                               "Withdrawn by customer to make changes")
