"""Replenishment workflow: request, approve, receive or cancel."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import ReplenishmentRequest, Stock, StockMovement
from .services import record_movement

Status = ReplenishmentRequest.Status
OPEN_STATUSES = (Status.REQUESTED, Status.APPROVED)


def suggested_quantity(stock):
    """Enough to bring available stock back to twice the reorder level (at least 1)."""
    available = stock.quantity - stock.reserved_quantity
    return max(stock.reorder_level * 2 - available, 1)


@transaction.atomic
def request_replenishment(stock_id, quantity, user, note=""):
    if quantity <= 0:
        raise ValidationError("Enter a quantity greater than 0.")
    stock = Stock.objects.select_for_update().get(pk=stock_id)
    if stock.replenishments.filter(status__in=OPEN_STATUSES).exists():
        raise ValidationError("This product already has an open replenishment request.")
    return ReplenishmentRequest.objects.create(
        stock=stock, quantity=quantity, note=note.strip()[:255], requested_by=user,
    )


def _lock_request(request_id):
    """Lock the stock row first, then the request, in the same order as task 5.3."""
    replenishment = ReplenishmentRequest.objects.get(pk=request_id)
    Stock.objects.select_for_update().get(pk=replenishment.stock_id)
    return ReplenishmentRequest.objects.select_for_update().get(pk=request_id)


@transaction.atomic
def approve_replenishment(request_id, user):
    replenishment = _lock_request(request_id)
    if replenishment.status != Status.REQUESTED:
        raise ValidationError("Only a new request can be approved.")
    replenishment.status = Status.APPROVED
    replenishment.approved_by = user
    replenishment.approved_at = timezone.now()
    replenishment.save(update_fields=["status", "approved_by", "approved_at"])
    return replenishment


@transaction.atomic
def receive_replenishment(request_id, user):
    """Goods arrive: a stock-in movement is recorded, so the history stays complete."""
    replenishment = _lock_request(request_id)
    if replenishment.status != Status.APPROVED:
        raise ValidationError("Approve the request before receiving the goods.")
    record_movement(
        replenishment.stock_id, StockMovement.Type.IN, replenishment.quantity, user,
        reference=f"REPL-{replenishment.pk}", note="Goods received from replenishment",
    )
    replenishment.status = Status.RECEIVED
    replenishment.received_by = user
    replenishment.received_at = timezone.now()
    replenishment.save(update_fields=["status", "received_by", "received_at"])
    return replenishment


@transaction.atomic
def cancel_replenishment(request_id, user):
    replenishment = _lock_request(request_id)
    if replenishment.status not in OPEN_STATUSES:
        raise ValidationError("Only an open request can be cancelled.")
    replenishment.status = Status.CANCELLED
    replenishment.save(update_fields=["status"])
    return replenishment
