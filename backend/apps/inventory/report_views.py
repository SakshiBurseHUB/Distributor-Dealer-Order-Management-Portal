from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .models import Stock, Warehouse
from .reports import low_stock_items, warehouse_totals


def require_admin(user):
    if not user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied


@login_required
def stock_report(request):
    require_admin(request.user)
    warehouse = None
    chosen = request.GET.get("warehouse", "")
    if chosen.isdigit():
        warehouse = get_object_or_404(Warehouse, pk=int(chosen))
    lows = [
        {"row": row, "shortfall": row.reorder_level - row.available}
        for row in low_stock_items(warehouse)
    ]
    return render(request, "inventory/stock_report.html", {
        "lows": lows,
        "totals": warehouse_totals(),
        "warehouses": Warehouse.objects.order_by("code"),
        "selected": warehouse,
    })


@login_required
@require_POST
def set_reorder_level(request, pk):
    require_admin(request.user)
    stock = get_object_or_404(Stock.objects.select_related("product", "warehouse"), pk=pk)
    raw = request.POST.get("reorder_level", "").strip()
    if not raw.isdigit():
        messages.error(request, "Enter a whole number, 0 or more.")
    else:
        old = stock.reorder_level
        stock.reorder_level = int(raw)
        stock.save(update_fields=["reorder_level", "updated_at"])
        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   target=f"Reorder level for {stock.product.sku} at {stock.warehouse.code}: "
                          f"{old} to {stock.reorder_level}")
        messages.success(request, f"Reorder level set to {stock.reorder_level}.")
    return redirect("inventory:stock_detail", pk=stock.pk)
