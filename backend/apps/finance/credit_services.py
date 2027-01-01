"""Issue a credit note against an invoice."""

from decimal import ROUND_HALF_UP, Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import CreditNote, Invoice

PAISE = Decimal("0.01")


def _share(amount, part, whole):
    """The part of the amount in the same ratio as part to whole, rounded to paise."""
    if whole <= 0:
        return Decimal("0.00")
    return (amount * part / whole).quantize(PAISE, rounding=ROUND_HALF_UP)


@transaction.atomic
def issue_credit_note(invoice_id, amount, reason, user):
    invoice = Invoice.objects.select_for_update().get(pk=invoice_id)  # one change at a time
    amount = Decimal(amount).quantize(PAISE)
    if amount <= 0:
        raise ValidationError("Enter an amount greater than 0.")
    if not reason or not reason.strip():
        raise ValidationError("Give the reason for the credit note.")
    remaining = invoice.grand_total - invoice.credited_amount
    if amount > remaining:
        raise ValidationError(
            f"A credit note cannot be more than the invoice value still open ({remaining})."
        )

    # Split the amount in the same proportions as the invoice
    whole = invoice.grand_total
    taxable = _share(amount, invoice.taxable_amount, whole)
    cgst = _share(amount, invoice.cgst_total, whole)
    sgst = _share(amount, invoice.sgst_total, whole)
    igst = amount - taxable - cgst - sgst  # the rest, so the parts always add up

    return CreditNote.objects.create(
        invoice=invoice, amount=amount, taxable_part=taxable, cgst_part=cgst,
        sgst_part=sgst, igst_part=igst, reason=reason.strip()[:255], issued_by=user,
    )
