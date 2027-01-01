"""What a customer still owes. Used by the credit check."""

from decimal import Decimal

from .models import Invoice


def customer_outstanding(customer):
    total = Decimal("0.00")
    for invoice in Invoice.objects.filter(order__customer=customer):
        total += invoice.balance_due
    return total
