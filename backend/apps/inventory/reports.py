"""Stock reports: low-stock alerts and warehouse totals."""

from django.db.models import (
    Count, DecimalField, ExpressionWrapper, F, IntegerField, Sum,
)

from .models import Stock, Warehouse


def low_stock_items(warehouse=None):
    """Stock rows whose available quantity is at or below their reorder level.

    A reorder level of 0 means no alert for that product.
    Available = on hand minus reserved, so reserved stock is not counted as free.
    """
    rows = (
        Stock.objects.select_related("product", "warehouse")
        .annotate(available=ExpressionWrapper(
            F("quantity") - F("reserved_quantity"), output_field=IntegerField()))
        .filter(reorder_level__gt=0, available__lte=F("reorder_level"))
    )
    if warehouse is not None:
        rows = rows.filter(warehouse=warehouse)
    return rows.order_by("available", "product__name")


def warehouse_totals():
    """Count, stock on hand, reserved and value at the standard price, per warehouse."""
    value = ExpressionWrapper(
        F("stock_items__quantity") * F("stock_items__product__standard_price"),
        output_field=DecimalField(max_digits=18, decimal_places=2),
    )
    return (
        Warehouse.objects.annotate(
            items=Count("stock_items"),
            on_hand=Sum("stock_items__quantity"),
            reserved=Sum("stock_items__reserved_quantity"),
            value=Sum(value),
        ).order_by("code")
    )
