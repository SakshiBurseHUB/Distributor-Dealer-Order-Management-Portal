"""Chooses the price a customer pays for a product."""

from django.db.models import Q
from django.utils import timezone


def _valid_on(rules, on_date):
    """Return the newest rule that is valid on the given date, or None."""
    return (
        rules.filter(valid_from__lte=on_date)
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=on_date))
        .order_by("-valid_from", "-pk")
        .first()
    )


def get_price(product, customer=None, on_date=None):
    """Return (price, where_it_came_from).

    Order of priority:
    1. A special price for this one customer
    2. A price for the customer's type (all distributors or all dealers)
    3. The standard price of the product
    """
    on_date = on_date or timezone.localdate()
    if customer is not None:
        rule = _valid_on(product.price_rules.filter(customer=customer), on_date)
        if rule:
            return rule.price, "Special price for this customer"
        rule = _valid_on(
            product.price_rules.filter(customer_type=customer.customer_type), on_date
        )
        if rule:
            return rule.price, f"{customer.get_customer_type_display()} price"
    return product.standard_price, "Standard price"
