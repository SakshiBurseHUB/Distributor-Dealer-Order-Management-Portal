"""Dispatch and delivery. Stock leaves the warehouse only through the reservations."""

from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockReservation
from apps.inventory.reservation_services import dispatch_reservation
from apps.orders.models import Order, OrderStatus
from apps.finance.services import create_invoice
from apps.orders.services import change_order_status

from .models import ProofOfDelivery, Shipment

# The company's standard delivery promise, in days after dispatch
DEFAULT_DELIVERY_DAYS = 5


@transaction.atomic
def dispatch_order(order_id, transporter, tracking_number, user):
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.status != OrderStatus.PICKING_PACKING:
        raise ValidationError("Only a packed order can be dispatched.")
    transporter = (transporter or "").strip()
    if not transporter:
        raise ValidationError("Enter the transporter name.")

    # No row lock here: dispatch_reservation() locks the stock first, then the reservation
    reservations = list(StockReservation.objects.filter(
        reference=order.order_number, status=StockReservation.Status.ACTIVE))
    if not reservations:
        raise ValidationError("No reserved stock was found for this order.")
    for reservation in reservations:
        dispatch_reservation(reservation.pk, user)  # removes the stock and records the stock out

    shipment = Shipment.objects.create(
        order=order, transporter=transporter[:100],
        tracking_number=(tracking_number or "").strip()[:60], dispatched_by=user,
        expected_date=timezone.localdate() + timedelta(days=DEFAULT_DELIVERY_DAYS),
    )
    change_order_status(order.pk, OrderStatus.DISPATCHED, user,
                        f"Dispatched with {shipment.transporter}")
    create_invoice(order, user)  # the GST invoice is issued at dispatch
    return shipment


# Each action: (order status it must come from, new status for both the order and the shipment)
DELIVERY_STEPS = {
    "in_transit": (OrderStatus.DISPATCHED, OrderStatus.IN_TRANSIT),
    "delivered": (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED),
    "failed": (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERY_FAILED),
    "retry": (OrderStatus.DELIVERY_FAILED, OrderStatus.IN_TRANSIT),
}


@transaction.atomic
def update_delivery(shipment_id, action, user, reason=""):
    shipment = Shipment.objects.select_for_update().get(pk=shipment_id)
    if action not in DELIVERY_STEPS:
        raise ValidationError("Choose a valid delivery step.")
    from_status, new_status = DELIVERY_STEPS[action]
    if shipment.status != from_status:
        raise ValidationError("This step is not possible for the current delivery status.")
    if action == "failed" and not reason.strip():
        raise ValidationError("Give the reason the delivery failed.")

    if new_status == OrderStatus.DELIVERED and not ProofOfDelivery.objects.filter(shipment=shipment).exists():
        raise ValidationError("Upload the signed proof of delivery before marking this as delivered.")
    change_order_status(shipment.order_id, new_status, user, reason.strip() or "Delivery update")
    shipment.status = new_status
    if new_status == OrderStatus.DELIVERED:
        shipment.delivered_at = timezone.now()
    if new_status == OrderStatus.DELIVERY_FAILED:
        shipment.failure_reason = reason.strip()[:255]
    shipment.save(update_fields=["status", "delivered_at", "failure_reason"])
    return shipment
