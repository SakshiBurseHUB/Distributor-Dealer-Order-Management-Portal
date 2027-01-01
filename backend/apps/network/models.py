from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models, transaction

gst_validator = RegexValidator(
    r"^\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]$",
    "Enter a valid 15-character GST number.",
)


class Customer(models.Model):
    """A distributor or a dealer."""

    class Type(models.TextChoices):
        DISTRIBUTOR = "DISTRIBUTOR", "Distributor"
        DEALER = "DEALER", "Dealer"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Approval"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        SUSPENDED = "SUSPENDED", "Suspended"
        DEACTIVATED = "DEACTIVATED", "Deactivated"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="customer"
    )
    customer_type = models.CharField(max_length=20, choices=Type.choices)
    parent_distributor = models.ForeignKey(
        "self", null=True, blank=True,
        on_delete=models.PROTECT, related_name="dealers",
    )
    code = models.CharField(
        max_length=20, unique=True, null=True, blank=True, editable=False
    )
    company_name = models.CharField(max_length=200)
    gst_number = models.CharField(
        max_length=15, unique=True, null=True, blank=True, validators=[gst_validator]
    )
    address = models.TextField()
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)
    credit_limit = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(customer_type="DISTRIBUTOR",
                             parent_distributor__isnull=True)
                    | models.Q(customer_type="DEALER",
                               parent_distributor__isnull=False)
                ),
                name="network_customer_parent_rule",
            )
        ]

    def save(self, *args, **kwargs):
        # Empty GST is stored as NULL, so it is not treated as a duplicate
        self.gst_number = (self.gst_number or "").strip().upper() or None
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.code:
                prefix = "DST" if self.customer_type == self.Type.DISTRIBUTOR else "DLR"
                self.code = f"{prefix}-{self.pk:04d}"
                Customer.objects.filter(pk=self.pk).update(code=self.code)

    @property
    def outstanding_amount(self):
        """Total still owed on all invoices (task 8.3)."""
        from apps.finance.balances import customer_outstanding  # local import avoids a cycle
        return customer_outstanding(self)

    @property
    def available_credit(self):
        return self.credit_limit - self.outstanding_amount

    def __str__(self):
        return f"{self.code} - {self.company_name}"


class CustomerStatusHistory(models.Model):
    """Who changed a customer's status, when and why."""

    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="history"
    )
    old_status = models.CharField(max_length=20, choices=Customer.Status.choices)
    new_status = models.CharField(max_length=20, choices=Customer.Status.choices)
    note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class Document(models.Model):
    """A file uploaded by a distributor for verification."""

    class Type(models.TextChoices):
        GST_CERTIFICATE = "GST_CERTIFICATE", "GST certificate"
        PAN_CARD = "PAN_CARD", "PAN card"
        REGISTRATION = "REGISTRATION", "Business registration"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending review"
        VERIFIED = "VERIFIED", "Verified"
        REJECTED = "REJECTED", "Rejected"

    customer = models.ForeignKey(
        Customer, on_delete=models.PROTECT, related_name="documents"
    )
    document_type = models.CharField(max_length=20, choices=Type.choices)
    original_name = models.CharField(max_length=255)
    stored_name = models.CharField(max_length=80, unique=True)  # random name on disk
    content_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    review_note = models.CharField(max_length=255, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.PROTECT, related_name="+",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-uploaded_at", "-pk"]

    def __str__(self):
        return f"{self.get_document_type_display()}: {self.original_name}"
