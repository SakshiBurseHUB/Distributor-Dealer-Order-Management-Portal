from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Invoice, Payment


@transaction.atomic
def record_payment(invoice_id, amount, method, reference, paid_on, user):
    invoice = Invoice.objects.select_for_update().get(pk=invoice_id)  # one payment at a time
    if amount <= 0:
        raise ValidationError("Enter an amount greater than 0.")
    balance = invoice.balance_due
    if balance <= 0:
        raise ValidationError("This invoice is already fully paid.")
    if amount > balance:
        raise ValidationError(f"The payment is more than the balance due ({balance}).")
    return Payment.objects.create(
        invoice=invoice, amount=amount, method=method,
        reference=(reference or "").strip()[:60], paid_on=paid_on, recorded_by=user,
    )
