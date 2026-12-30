from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .models import ReplenishmentRequest, Stock
from .replenishment_forms import ReplenishmentForm
from .replenishment_services import (
    approve_replenishment, cancel_replenishment, receive_replenishment,
    request_replenishment, suggested_quantity,
)


def require_admin(user):
    if not user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied


@login_required
def replenishment_list(request):
    require_admin(request.user)
    rows = ReplenishmentRequest.objects.select_related(
        "stock__product", "stock__warehouse", "requested_by"
    )[:200]
    return render(request, "inventory/replenishment_list.html", {"rows": rows})


@login_required
def replenishment_new(request, pk):
    require_admin(request.user)
    stock = get_object_or_404(Stock.objects.select_related("product", "warehouse"), pk=pk)
    suggestion = suggested_quantity(stock)
    if request.method == "POST":
        form = ReplenishmentForm(request.POST)
        if form.is_valid():
            try:
                replenishment = request_replenishment(
                    stock.pk, form.cleaned_data["quantity"], request.user, form.cleaned_data["note"])
            except ValidationError as problem:
                messages.error(request, problem.messages[0])
            else:
                log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                           target=f"Replenishment request {replenishment.pk}: "
                                  f"{replenishment.quantity} of {stock.product.sku}")
                messages.success(request, "Replenishment requested.")
                return redirect("inventory:replenishment_list")
    else:
        form = ReplenishmentForm(initial={"quantity": suggestion})
    return render(request, "inventory/replenishment_form.html", {
        "stock": stock, "form": form, "suggestion": suggestion,
    })


ACTIONS = {
    "approve": approve_replenishment,
    "receive": receive_replenishment,
    "cancel": cancel_replenishment,
}


@login_required
@require_POST
def replenishment_action(request, pk):
    require_admin(request.user)
    action = ACTIONS.get(request.POST.get("action", ""))
    if action is None:
        messages.error(request, "Choose a valid action.")
    else:
        try:
            replenishment = action(pk, request.user)
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                       target=f"Replenishment {pk} is {replenishment.get_status_display()}")
            messages.success(request, f"Request is now {replenishment.get_status_display()}.")
    return redirect("inventory:replenishment_list")
