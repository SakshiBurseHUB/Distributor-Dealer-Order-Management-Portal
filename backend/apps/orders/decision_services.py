"""The company's decisions on an order: approve, reject, hold and resume."""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.inventory.models import Stock
from apps.inventory.reservation_services import reserve_stock

from .models import Order, OrderStatus
from .services import change_order_status


@transaction.atomic
def approve_order(order_id, user):
    """Approve the order and reserve its stock, or change nothing at all.

    Every stock row for the products is locked first, so no other order can
    take the stock between the check and the reservation.
    """
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != OrderStatus.PENDING_APPROVAL:
        raise ValidationError("Only an order waiting for approval can be approved.")

    plan, shortages = [], []
    for item in order.items.select_related("product"):
        rows = list(Stock.objects.select_for_update()
                    .filter(product=item.product).order_by("pk"))
        free_total = sum(max(row.quantity - row.reserved_quantity, 0) for row in rows)
        if free_total < item.quantity:
            shortages.append(
                f"{item.product.sku}: {item.quantity} needed, only {free_total} free in stock."
            )
        plan.append((item, rows))
    if shortages:
        raise ValidationError(shortages)  # nothing has been reserved yet

    for item, rows in plan:
        needed = item.quantity
        for row in rows:
            free = row.quantity - row.reserved_quantity
            if needed <= 0:
                break
            if free <= 0:
                continue
            take = min(free, needed)
            reserve_stock(row.pk, take, order.order_number, user)
            needed -= take

    change_order_status(order.pk, OrderStatus.APPROVED, user, "Approved by company admin")
    change_order_status(order.pk, OrderStatus.STOCK_ALLOCATED, user, "Stock reserved for the order")
    return order


def _require_reason(reason, action):
    if not reason.strip():
        raise ValidationError(f"Give a reason to {action} this order.")


@transaction.atomic
def reject_order(order_id, user, reason):
    _require_reason(reason, "reject")
    return change_order_status(order_id, OrderStatus.REJECTED, user, reason)


@transaction.atomic
def hold_order(order_id, user, reason):
    _require_reason(reason, "put on hold")
    return change_order_status(order_id, OrderStatus.ON_HOLD, user, reason)


@transaction.atomic
def resume_order(order_id, user):
    return change_order_status(order_id, OrderStatus.PENDING_APPROVAL, user,
                               "Approval resumed")
