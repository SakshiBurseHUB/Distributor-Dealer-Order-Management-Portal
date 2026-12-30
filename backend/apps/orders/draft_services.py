"""Draft orders: add, change and remove products. Only a draft can be changed."""

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.products.quotes import quote_price

from .models import Order, OrderItem, OrderStatus
from .totals import recalculate_totals


def _lock_draft(order_id):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != OrderStatus.DRAFT:
        raise ValidationError("This order has been placed, so it can no longer be changed.")
    return order


@transaction.atomic
def set_draft_item(order_id, product, quantity):
    """Add a product to the draft, or change its quantity.

    quote_price() checks the minimum order quantity, the product status and the
    customer's approval, then gives the price. The price is saved on the item,
    so a later price change does not alter this draft's price until the item is changed.
    """
    order = _lock_draft(order_id)
    quote = quote_price(product, order.customer, quantity)
    item, _ = OrderItem.objects.update_or_create(
        order=order, product=product,
        defaults={
            "quantity": quantity,
            "unit_price": quote.base_price,
            "discount_percent": quote.discount_percent,
            "gst_percent": quote.gst_percent,
            "line_total": quote.subtotal,
        },
    )
    recalculate_totals(order)
    return item


@transaction.atomic
def remove_draft_item(item_id):
    item = OrderItem.objects.select_related("order").get(pk=item_id)
    order = _lock_draft(item.order_id)
    item.delete()
    recalculate_totals(order)
