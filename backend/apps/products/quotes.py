"""One place that works out what a customer pays for a quantity of a product.

Phase 6 (orders) will call quote_price() so every screen uses the same rules.
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.network.models import Customer

from .discounts import unit_price_for_quantity

PAISE = Decimal("0.01")  # money is rounded to paise (1/100 rupee)


@dataclass(frozen=True)
class PriceQuote:
    quantity: int
    base_price: Decimal        # price before any quantity discount
    price_source: str          # where the base price came from
    discount_percent: Decimal  # quantity discount applied
    unit_price: Decimal        # price per unit after discount
    subtotal: Decimal          # unit price x quantity, before GST
    gst_percent: int
    gst_amount: Decimal
    total: Decimal             # subtotal plus GST


def quote_price(product, customer, quantity, on_date=None):
    """Return a PriceQuote, or raise ValidationError if the order is not allowed."""
    on_date = on_date or timezone.localdate()

    if quantity < 1:
        raise ValidationError("Quantity must be at least 1.")
    if not product.is_active:
        raise ValidationError("This product is discontinued.")
    if quantity < product.minimum_order_quantity:
        raise ValidationError(
            f"Minimum order quantity for {product.sku} is {product.minimum_order_quantity}."
        )
    if customer is not None and customer.status != Customer.Status.APPROVED:
        raise ValidationError("This account is not approved, so it cannot order.")

    unit, base, percent, source = unit_price_for_quantity(product, customer, quantity, on_date)
    subtotal = (unit * quantity).quantize(PAISE, rounding=ROUND_HALF_UP)
    gst_amount = (subtotal * product.gst_percent / Decimal("100")).quantize(
        PAISE, rounding=ROUND_HALF_UP
    )
    return PriceQuote(
        quantity=quantity,
        base_price=base,
        price_source=source,
        discount_percent=percent,
        unit_price=unit,
        subtotal=subtotal,
        gst_percent=product.gst_percent,
        gst_amount=gst_amount,
        total=subtotal + gst_amount,
    )
