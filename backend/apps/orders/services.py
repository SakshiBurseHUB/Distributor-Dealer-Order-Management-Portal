"""Order actions. Every status change is checked and recorded here."""

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Order, OrderStatus, OrderStatusHistory
from .rules import can_move


@transaction.atomic
def create_order(customer, user):
    order = Order.objects.create(customer=customer, created_by=user)
    OrderStatusHistory.objects.create(
        order=order, old_status="", new_status=OrderStatus.DRAFT,
        note="Order created", changed_by=user,
    )
    return order


@transaction.atomic
def change_order_status(order_id, new_status, user, note=""):
    order = Order.objects.select_for_update().get(pk=order_id)  # lock while changing
    old_status = order.status
    if not can_move(old_status, new_status):
        raise ValidationError(
            f"An order cannot move from {OrderStatus(old_status).label} "
            f"to {OrderStatus(new_status).label}."
        )
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    OrderStatusHistory.objects.create(
        order=order, old_status=old_status, new_status=new_status,
        note=note.strip()[:255], changed_by=user,
    )
    return order
