"""Place an order: check prices, stock and credit, then move it to Pending approval.

Problems are returned as a list instead of raised, so the dealer sees all of them at once.
An empty list means the order was placed.
"""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, IntegerField, ExpressionWrapper, Sum

from apps.network.credit import check_credit
from apps.products.quotes import quote_price
from apps.inventory.models import Stock

from .models import Order, OrderStatus
from .services import change_order_status
from .totals import recalculate_totals


def refresh_prices(order):
    """Check every line against today's rules and update prices that have changed.

    Returns the problems found. A changed price is saved, so the dealer sees the new figure.
    """
    problems = []
    for item in order.items.select_related("product"):
        try:
            quote = quote_price(item.product, order.customer, item.quantity)
        except ValidationError as problem:
            problems.append(f"{item.product.sku}: {problem.messages[0]}")
            continue
        new_values = (quote.base_price, quote.discount_percent, quote.gst_percent)
        old_values = (item.unit_price, item.discount_percent, item.gst_percent)
        if new_values != old_values:
            item.unit_price, item.discount_percent, item.gst_percent = new_values
            item.save(update_fields=["unit_price", "discount_percent", "gst_percent"])
            problems.append(
                f"{item.product.sku}: the price has changed to {quote.unit_price} per unit. "
                f"Please review the order and place it again."
            )
    return problems


def check_stock(order):
    """Each product must have enough free stock across all warehouses."""
    problems = []
    for item in order.items.select_related("product"):
        free = (
            Stock.objects.filter(product=item.product)
            .aggregate(free=Sum(ExpressionWrapper(
                F("quantity") - F("reserved_quantity"), output_field=IntegerField())))["free"]
        ) or 0
        if item.quantity > free:
            problems.append(
                f"{item.product.sku}: only {free} units are free in stock, "
                f"but {item.quantity} were ordered."
            )
    return problems


def check_credit_limit(order):
    try:
        check_credit(order.customer, order.grand_total)
    except ValidationError as problem:
        return list(problem.messages)
    return []


@transaction.atomic
def submit_order(order_id, user):
    order = Order.objects.select_for_update().get(pk=order_id)  # only one request places it
    if order.status != OrderStatus.DRAFT:
        raise ValidationError("Only a draft order can be placed.")
    if not order.items.exists():
        return ["Add at least one product before placing the order."]

    problems = refresh_prices(order)
    recalculate_totals(order)

    # Lock the stock rows of these products, so two orders cannot both take the last units
    product_ids = [item.product_id for item in order.items.all()]
    list(Stock.objects.select_for_update().filter(product_id__in=product_ids).order_by("pk"))

    problems += check_stock(order)
    problems += check_credit_limit(order)
    if problems:
        return problems  # the order stays a draft, with any new prices saved

    change_order_status(order.pk, OrderStatus.PLACED, user, "Placed by customer")
    change_order_status(order.pk, OrderStatus.PENDING_APPROVAL, user, "Waiting for company approval")
    return []
