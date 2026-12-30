from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .models import Stock
from .movement_forms import StockMovementForm
from .reservation_forms import ReservationForm
from .services import record_movement


def require_admin(user):
    if not user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied


@login_required
def stock_detail(request, pk):
    require_admin(request.user)
    stock = get_object_or_404(Stock.objects.select_related("product", "warehouse"), pk=pk)
    return render(request, "inventory/stock_detail.html", {
        "stock": stock,
        "movements": stock.movements.select_related("created_by")[:50],
        "form": StockMovementForm(),
        "reservations": stock.reservations.all()[:50],
        "reserve_form": ReservationForm(),
    })


@login_required
@require_POST
def record_stock_movement(request, pk):
    require_admin(request.user)
    stock = get_object_or_404(Stock.objects.select_related("product", "warehouse"), pk=pk)
    form = StockMovementForm(request.POST)
    if form.is_valid():
        try:
            movement = record_movement(
                stock.pk, form.cleaned_data["movement_type"], form.cleaned_data["quantity"],
                request.user, form.cleaned_data["reference"], form.cleaned_data["note"],
            )
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            log_action(
                AuditLog.Action.UPDATE, user=request.user, request=request,
                target=(f"Stock {stock.product.sku} at {stock.warehouse.code}: "
                        f"{movement.get_movement_type_display()} {movement.quantity}, "
                        f"balance {movement.balance_after}"),
            )
            messages.success(request, f"Stock updated. New balance: {movement.balance_after}.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("inventory:stock_detail", pk=stock.pk)
