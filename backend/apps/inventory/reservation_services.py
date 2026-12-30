"""Reserve, release and dispatch stock. Used by orders (Phase 6) and dispatch (Phase 7)."""

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Stock, StockMovement, StockReservation


def _lock_stock_and_reservation(reservation_id):
    """Lock the stock row first, then the reservation row.

    Every task uses this same order, which prevents two requests from waiting
    on each other forever (a deadlock).
    """
    reservation = StockReservation.objects.get(pk=reservation_id)
    stock = Stock.objects.select_for_update().get(pk=reservation.stock_id)
    reservation = StockReservation.objects.select_for_update().get(pk=reservation_id)
    if reservation.status != StockReservation.Status.ACTIVE:
        raise ValidationError("This reservation is no longer active.")
    return stock, reservation


@transaction.atomic
def reserve_stock(stock_id, quantity, reference, user):
    """Hold units for an order if enough free stock exists."""
    if quantity <= 0:
        raise ValidationError("Enter a quantity greater than 0.")
    stock = Stock.objects.select_for_update().get(pk=stock_id)  # other requests wait here
    free = stock.quantity - stock.reserved_quantity
    if quantity > free:
        raise ValidationError(f"Only {max(free, 0)} free units are available.")
    stock.reserved_quantity += quantity
    stock.save(update_fields=["reserved_quantity", "updated_at"])
    return StockReservation.objects.create(
        stock=stock, quantity=quantity, reference=reference.strip()[:60], created_by=user,
    )


@transaction.atomic
def release_reservation(reservation_id, user):
    """Cancel a reservation and free the units again."""
    stock, reservation = _lock_stock_and_reservation(reservation_id)
    stock.reserved_quantity -= reservation.quantity
    stock.save(update_fields=["reserved_quantity", "updated_at"])
    reservation.status = StockReservation.Status.RELEASED
    reservation.closed_at = timezone.now()
    reservation.save(update_fields=["status", "closed_at"])
    return reservation


@transaction.atomic
def dispatch_reservation(reservation_id, user):
    """Goods leave the warehouse: remove the stock and record a stock out."""
    stock, reservation = _lock_stock_and_reservation(reservation_id)
    stock.reserved_quantity -= reservation.quantity
    stock.quantity -= reservation.quantity
    stock.save(update_fields=["quantity", "reserved_quantity", "updated_at"])
    reservation.status = StockReservation.Status.CONSUMED
    reservation.closed_at = timezone.now()
    reservation.save(update_fields=["status", "closed_at"])
    StockMovement.objects.create(
        stock=stock, movement_type=StockMovement.Type.OUT, quantity=-reservation.quantity,
        balance_after=stock.quantity, reference=reservation.reference,
        note="Dispatched from reservation", created_by=user,
    )
    return reservation
