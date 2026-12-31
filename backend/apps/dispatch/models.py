from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from apps.orders.models import OrderStatus


class Shipment(models.Model):
    """One dispatch of an order: who carries it, the tracking number, and how it went.

    Partial shipments (several shipments for one order) are added in task 12.2.
    """

    class Status(models.TextChoices):
        DISPATCHED = OrderStatus.DISPATCHED, "Dispatched"
        IN_TRANSIT = OrderStatus.IN_TRANSIT, "In transit"
        DELIVERED = OrderStatus.DELIVERED, "Delivered"
        DELIVERY_FAILED = OrderStatus.DELIVERY_FAILED, "Delivery failed"

    shipment_number = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)
    order = models.ForeignKey("orders.Order", on_delete=models.PROTECT, related_name="shipments")
    transporter = models.CharField(max_length=100)
    tracking_number = models.CharField(max_length=60, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DISPATCHED)
    failure_reason = models.CharField(max_length=255, blank=True)
    dispatched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    dispatched_at = models.DateTimeField(auto_now_add=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    expected_date = models.DateField(null=True, blank=True)  # empty for older shipments

    class Meta:
        ordering = ["-dispatched_at", "-pk"]

    @property
    def is_delayed(self):
        """Past the expected date and not yet delivered."""
        return bool(
            self.expected_date
            and self.status != OrderStatus.DELIVERED
            and self.expected_date < timezone.localdate()
        )

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.shipment_number:
                self.shipment_number = f"SHP-{self.pk:06d}"
                Shipment.objects.filter(pk=self.pk).update(shipment_number=self.shipment_number)

    def __str__(self):
        return f"{self.shipment_number or 'New'} ({self.get_status_display()})"


class ProofOfDelivery(models.Model):
    """The signed photo or PDF that proves the customer received the goods. One per shipment."""

    shipment = models.OneToOneField(Shipment, on_delete=models.PROTECT, related_name="proof")
    received_by_name = models.CharField(max_length=100)
    stored_name = models.CharField(max_length=80, unique=True)  # random name on disk
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=50)
    size = models.PositiveIntegerField()
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Proof for {self.shipment.shipment_number} (received by {self.received_by_name})"
