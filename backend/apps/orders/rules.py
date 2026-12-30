"""Which status changes are allowed. Change this table if the mentor decides differently."""

from .models import OrderStatus as S

ALLOWED_MOVES = {
    S.DRAFT: {S.PLACED, S.CANCELLED},
    S.PLACED: {S.PENDING_APPROVAL, S.CANCELLED},
    S.PENDING_APPROVAL: {S.APPROVED, S.REJECTED, S.ON_HOLD, S.CANCELLED, S.DRAFT},  # DRAFT = withdraw to edit
    S.ON_HOLD: {S.PENDING_APPROVAL, S.REJECTED, S.CANCELLED},
    S.APPROVED: {S.STOCK_ALLOCATED},            # no cancel after approval
    S.STOCK_ALLOCATED: {S.PICKING_PACKING},
    S.PICKING_PACKING: {S.DISPATCHED, S.PARTIALLY_FULFILLED},
    S.PARTIALLY_FULFILLED: {S.DISPATCHED},
    S.DISPATCHED: {S.IN_TRANSIT},
    S.IN_TRANSIT: {S.DELIVERED, S.DELIVERY_FAILED},
    S.DELIVERY_FAILED: {S.IN_TRANSIT},          # retry delivery
    S.DELIVERED: {S.COMPLETED},
    S.REJECTED: set(),                          # final
    S.CANCELLED: set(),                         # final
    S.COMPLETED: set(),                         # final
}


def can_move(old_status, new_status):
    return new_status in ALLOWED_MOVES.get(old_status, set())
