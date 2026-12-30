from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .models import Stock, StockReservation
from .reservation_forms import ReservationForm
from .reservation_services import dispatch_reservation, release_reservation, reserve_stock


def require_admin(user):
    if not user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied


def _show_errors(request, form):
    for errors in form.errors.values():
        for error in errors:
            messages.error(request, error)


@login_required
@require_POST
def reserve_view(request, pk):
    require_admin(request.user)
    stock = get_object_or_404(Stock.objects.select_related("product", "warehouse"), pk=pk)
    form = ReservationForm(request.POST)
    if form.is_valid():
        try:
            reservation = reserve_stock(stock.pk, form.cleaned_data["quantity"],
                                        form.cleaned_data["reference"], request.user)
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       target=f"Reserved {reservation.quantity} of {stock.product.sku} "
                              f"at {stock.warehouse.code}")
            messages.success(request, f"{reservation.quantity} units reserved.")
    else:
        _show_errors(request, form)
    return redirect("inventory:stock_detail", pk=stock.pk)


@login_required
@require_POST
def release_view(request, pk):
    require_admin(request.user)
    reservation = get_object_or_404(StockReservation.objects.select_related("stock"), pk=pk)
    try:
        release_reservation(reservation.pk, request.user)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   target=f"Reservation {reservation.pk} released")
        messages.success(request, "Reservation released. The stock is free again.")
    return redirect("inventory:stock_detail", pk=reservation.stock_id)


@login_required
@require_POST
def dispatch_view(request, pk):
    require_admin(request.user)
    reservation = get_object_or_404(StockReservation.objects.select_related("stock"), pk=pk)
    try:
        dispatch_reservation(reservation.pk, request.user)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   target=f"Reservation {reservation.pk} dispatched")
        messages.success(request, "Goods dispatched. Stock has been reduced.")
    return redirect("inventory:stock_detail", pk=reservation.stock_id)
