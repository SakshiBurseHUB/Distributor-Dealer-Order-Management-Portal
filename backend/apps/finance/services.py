"""Issue the GST invoice for an order. Called at dispatch."""

from decimal import ROUND_HALF_UP, Decimal

from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import Invoice, InvoiceLine

PAISE = Decimal("0.01")
HUNDRED = Decimal("100")
PAYMENT_DAYS = 30  # the company's standard credit period; change if the mentor agrees another


def _money(value):
    return value.quantize(PAISE, rounding=ROUND_HALF_UP)


def _same_state(a, b):
    return (a or "").strip().lower() == (b or "").strip().lower()


@transaction.atomic
def create_invoice(order, user):
    """Create the invoice once. A second call returns the same invoice.

    Same state as the company: CGST and SGST, each half of the GST.
    Another state: IGST for the whole GST.
    """
    existing = Invoice.objects.filter(order=order).first()
    if existing:
        return existing

    customer = order.customer
    company_state = getattr(settings, "COMPANY_STATE", "Maharashtra")
    intra_state = _same_state(customer.state, company_state)

    invoice = Invoice.objects.create(
        order=order,
        customer_name=customer.company_name,
        customer_gstin=customer.gst_number or "",
        customer_address=f"{customer.address}, {customer.city}, {customer.state} {customer.pincode}",
        supplier_state=company_state,
        place_of_supply=customer.state,
        due_date=timezone.localdate() + timedelta(days=PAYMENT_DAYS),
        issued_by=user,
    )

    taxable_total = cgst_total = sgst_total = igst_total = Decimal("0")
    for item in order.items.select_related("product"):
        taxable = _money(item.line_total)
        gst = _money(taxable * item.gst_percent / HUNDRED)
        if intra_state:
            cgst = _money(gst / 2)
            sgst = gst - cgst
            igst = Decimal("0")
        else:
            cgst = sgst = Decimal("0")
            igst = gst
        InvoiceLine.objects.create(
            invoice=invoice, sku=item.product.sku, description=item.product.name,
            quantity=item.quantity, unit_price=item.unit_price,
            discount_percent=item.discount_percent, taxable_value=taxable,
            gst_percent=item.gst_percent, cgst=cgst, sgst=sgst, igst=igst,
            line_total=taxable + gst,
        )
        taxable_total += taxable
        cgst_total += cgst
        sgst_total += sgst
        igst_total += igst

    invoice.taxable_amount = taxable_total
    invoice.cgst_total = cgst_total
    invoice.sgst_total = sgst_total
    invoice.igst_total = igst_total
    invoice.grand_total = taxable_total + cgst_total + sgst_total + igst_total
    invoice.save(update_fields=["taxable_amount", "cgst_total", "sgst_total",
                                "igst_total", "grand_total"])
    return invoice
