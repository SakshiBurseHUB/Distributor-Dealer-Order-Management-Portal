from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.orders.models import Order, OrderStatus

from .picking import picking_lines, require_picking_role, start_picking

WORK_STATUSES = (OrderStatus.STOCK_ALLOCATED, OrderStatus.PICKING_PACKING)


@login_required
def picking_list(request):
    require_picking_role(request.user)
    orders = Order.objects.filter(status__in=WORK_STATUSES).select_related("customer")
    return render(request, "dispatch/picking_list.html", {"orders": orders})


@login_required
def packing_list(request, pk):
    require_picking_role(request.user)
    order = get_object_or_404(Order.objects.select_related("customer"), pk=pk, status__in=WORK_STATUSES)
    return render(request, "dispatch/packing_list.html", {
        "order": order, "groups": picking_lines(order),
    })


@login_required
@require_POST
def start_picking_view(request, pk):
    require_picking_role(request.user)
    order = get_object_or_404(Order, pk=pk)
    try:
        start_picking(order.pk, request.user)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   target=f"Picking started for {order.order_number}")
        messages.success(request, "Picking started.")
    return redirect("dispatch:packing_list", pk=order.pk)
