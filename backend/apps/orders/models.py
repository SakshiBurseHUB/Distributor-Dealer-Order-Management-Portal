from decimal import Decimal

from django.conf import settings
from django.db import models, transaction


class OrderStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PLACED = "PLACED", "Placed"
    PENDING_APPROVAL = "PENDING_APPROVAL", "Pending approval"
    ON_HOLD = "ON_HOLD", "On hold"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"
    STOCK_ALLOCATED = "STOCK_ALLOCATED", "Stock allocated"
    PICKING_PACKING = "PICKING_PACKING", "Picking and packing"
    PARTIALLY_FULFILLED = "PARTIALLY_FULFILLED", "Partially fulfilled"
    DISPATCHED = "DISPATCHED", "Dispatched"
    IN_TRANSIT = "IN_TRANSIT", "In transit"
    DELIVERY_FAILED = "DELIVERY_FAILED", "Delivery failed"
    DELIVERED = "DELIVERED", "Delivered"
    COMPLETED = "COMPLETED", "Completed"


class Order(models.Model):
    """An order placed by a dealer or distributor."""

    order_number = models.CharField(max_length=20, unique=True, null=True, blank=True, editable=False)
    customer = models.ForeignKey(
        "network.Customer", on_delete=models.PROTECT, related_name="orders",
    )
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.DRAFT)
    subtotal = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    discount_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    gst_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    grand_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)
            if not self.order_number:
                self.order_number = f"ORD-{self.pk:06d}"
                Order.objects.filter(pk=self.pk).update(order_number=self.order_number)

    def __str__(self):
        return f"{self.order_number or 'New'} ({self.get_status_display()})"


class OrderItem(models.Model):
    """One product line. Prices are copied here, so later price changes do not alter this order."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("products.Product", on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    gst_percent = models.PositiveSmallIntegerField()
    line_total = models.DecimalField(max_digits=14, decimal_places=2)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="orders_item_quantity_positive"),
        ]

    def __str__(self):
        return f"{self.quantity} x {self.product.sku}"


class OrderStatusHistory(models.Model):
    """Every status change, with who made it and when. Never edited or deleted."""

    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="history")
    old_status = models.CharField(max_length=20, blank=True)
    new_status = models.CharField(max_length=20, choices=OrderStatus.choices)
    note = models.CharField(max_length=255, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+",
    )
    changed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["changed_at", "pk"]
        verbose_name_plural = "order status history"

    def __str__(self):
        return f"{self.order.order_number}: {self.old_status or 'new'} to {self.new_status}"
