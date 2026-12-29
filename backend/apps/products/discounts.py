"""Quantity discounts and the final price per unit."""

from decimal import ROUND_HALF_UP, Decimal

from django.db.models import Q
from django.utils import timezone

from .pricing import get_price


def get_discount_percent(product, quantity, on_date=None):
    """Return the best valid discount for this quantity (0 if none applies).

    Because a larger quantity qualifies for at least the same rules,
    a larger order never gets a smaller discount.
    """
    on_date = on_date or timezone.localdate()
    rule = (
        product.quantity_discounts.filter(min_quantity__lte=quantity, valid_from__lte=on_date)
        .filter(Q(valid_to__isnull=True) | Q(valid_to__gte=on_date))
        .order_by("-discount_percent", "-min_quantity", "-pk")
        .first()
    )
    return rule.discount_percent if rule else Decimal("0")


def unit_price_for_quantity(product, customer, quantity, on_date=None):
    """Return (final_unit_price, price_before_discount, discount_percent, price_source)."""
    base, source = get_price(product, customer, on_date)
    percent = get_discount_percent(product, quantity, on_date)
    final = (base * (Decimal("100") - percent) / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return final, base, percent, source
