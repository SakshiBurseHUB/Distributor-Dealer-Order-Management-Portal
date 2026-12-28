"""Credit limit rules for distributors and dealers."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Customer


@transaction.atomic
def set_credit_limit(customer_id, amount):
    """Save a new limit, but never below what the customer already owes."""
    customer = Customer.objects.select_for_update().get(pk=customer_id)
    amount = Decimal(amount)
    if amount < 0:
        raise ValidationError("Credit limit cannot be negative.")
    if amount < customer.outstanding_amount:
        raise ValidationError(
            f"The limit cannot be below the amount already owed ({customer.outstanding_amount})."
        )
    customer.credit_limit = amount
    customer.save(update_fields=["credit_limit", "updated_at"])
    return customer


def check_credit(customer, order_total):
    """Raise an error if an order is larger than the available credit.
    Orders will call this in Phase 6 before they are confirmed."""
    available = customer.available_credit
    if Decimal(order_total) > available:
        raise ValidationError(
            f"This order is more than the available credit of {available}."
        )
