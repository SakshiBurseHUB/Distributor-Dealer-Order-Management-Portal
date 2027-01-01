"""Receivables ageing: how long each unpaid invoice has been past its due date."""

from decimal import Decimal

from django.utils import timezone

from .models import Invoice

BUCKETS = ["Not yet due", "1-30 days", "31-60 days", "61-90 days", "Over 90 days"]


def bucket_for(days_past_due):
    if days_past_due <= 0:
        return "Not yet due"
    if days_past_due <= 30:
        return "1-30 days"
    if days_past_due <= 60:
        return "31-60 days"
    if days_past_due <= 90:
        return "61-90 days"
    return "Over 90 days"


def ageing_report(today=None):
    """Totals for each age band, and one row per customer. Only invoices still owing money."""
    today = today or timezone.localdate()
    totals = {label: Decimal("0.00") for label in BUCKETS}
    customers = {}

    for invoice in Invoice.objects.select_related("order__customer"):
        balance = invoice.balance_due
        if balance <= 0 or invoice.due_date is None:
            continue
        label = bucket_for((today - invoice.due_date).days)
        totals[label] += balance

        customer = invoice.order.customer
        row = customers.setdefault(customer.pk, {
            "customer": customer,
            "buckets": {label: Decimal("0.00") for label in BUCKETS},
            "total": Decimal("0.00"),
        })
        row["buckets"][label] += balance
        row["total"] += balance

    return {
        "today": today,
        "buckets": BUCKETS,
        "totals": totals,
        "grand_total": sum(totals.values(), Decimal("0.00")),
        "customers": sorted(customers.values(), key=lambda r: r["customer"].company_name),
    }
