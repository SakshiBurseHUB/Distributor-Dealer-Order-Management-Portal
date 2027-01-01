from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.db.models import Sum
from django.utils import timezone


class Invoice(models.Model):
    """The GST tax invoice for a dispatched order. Its figures are fixed once issued."""

    order = models.OneToOneField("orders.Order", on_delete=models.PROTECT, related_name="invoice")
    invoice_number = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)
    customer_name = models.CharField(max_length=200)
    customer_gstin = models.CharField(max_length=15, blank=True)
    customer_address = models.TextField(blank=True)
    supplier_state = models.CharField(max_length=100)
    place_of_supply = models.CharField(max_length=100)
    taxable_amount = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    cgst_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    sgst_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    igst_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    due_date = models.DateField(null=True, blank=True)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at", "-pk"]

    @property
    def paid_amount(self):
        return self.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def credited_amount(self):
        return self.credit_notes.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def balance_due(self):
        return self.grand_total - self.paid_amount - self.credited_amount

    @property
    def payment_status(self):
        if self.balance_due <= 0:
            return "Paid"
        return "Part paid" if self.paid_amount > 0 else "Unpaid"

    @property
    def is_overdue(self):
        return bool(self.due_date and self.balance_due > 0
                    and self.due_date < timezone.localdate())

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.invoice_number:
                self.invoice_number = f"INV-{self.pk:06d}"
                Invoice.objects.filter(pk=self.pk).update(invoice_number=self.invoice_number)

    def __str__(self):
        return self.invoice_number or "New invoice"


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    sku = models.CharField(max_length=40)
    description = models.CharField(max_length=200)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    taxable_value = models.DecimalField(max_digits=14, decimal_places=2)
    gst_percent = models.PositiveSmallIntegerField()
    cgst = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    sgst = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    igst = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    def __str__(self):
        return f"{self.sku} x {self.quantity}"


class Payment(models.Model):
    """Money received against an invoice. Payments are never edited or deleted."""

    class Method(models.TextChoices):
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank transfer"
        CHEQUE = "CHEQUE", "Cheque"
        UPI = "UPI", "UPI"
        OTHER = "OTHER", "Other"

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(max_length=60, blank=True)
    paid_on = models.DateField()
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_on", "-pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="finance_payment_positive"),
        ]

    def __str__(self):
        return f"{self.amount} for {self.invoice} ({self.get_method_display()})"


class CreditNote(models.Model):
    """Reduces what the customer owes. The original invoice is never changed.

    The amount includes GST. Its tax parts are saved too, so the GST figures stay correct.
    """

    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="credit_notes")
    credit_note_number = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    taxable_part = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    cgst_part = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    sgst_part = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    igst_part = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    reason = models.CharField(max_length=255)
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    issued_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-issued_at", "-pk"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="finance_credit_note_positive"),
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.credit_note_number:
                self.credit_note_number = f"CN-{self.pk:06d}"
                CreditNote.objects.filter(pk=self.pk).update(credit_note_number=self.credit_note_number)

    def __str__(self):
        return f"{self.credit_note_number or 'New'} for {self.invoice}"
