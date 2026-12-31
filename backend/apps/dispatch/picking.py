"""Picking and packing. The picking list comes from the stock reservations made at approval."""

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction

from apps.accounts.models import Role
from apps.inventory.models import StockReservation
from apps.orders.models import Order, OrderStatus
from apps.orders.services import change_order_status

PICKING_ROLES = (Role.COMPANY_ADMIN, Role.WAREHOUSE_MANAGER)


def require_picking_role(user):
    if user.role not in PICKING_ROLES:
        raise PermissionDenied


def picking_lines(order):
    """What to take from which warehouse, grouped by warehouse, for this order."""
    reservations = (
        StockReservation.objects.filter(reference=order.order_number,
                                        status=StockReservation.Status.ACTIVE)
        .select_related("stock__warehouse", "stock__product")
        .order_by("stock__warehouse__code", "stock__product__name")
    )
    groups = {}
    for row in reservations:
        groups.setdefault(row.stock.warehouse, []).append({
            "sku": row.stock.product.sku,
            "name": row.stock.product.name,
            "unit": row.stock.product.get_unit_display(),
            "quantity": row.quantity,
        })
    return [{"warehouse": warehouse, "lines": lines} for warehouse, lines in groups.items()]


@transaction.atomic
def start_picking(order_id, user):
    """Stock allocated -> picking and packing. Only the warehouse team starts this."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != OrderStatus.STOCK_ALLOCATED:
        raise ValidationError("Picking can start only for an order whose stock is allocated.")
    return change_order_status(order.pk, OrderStatus.PICKING_PACKING, user,
                               "Picking and packing started")
