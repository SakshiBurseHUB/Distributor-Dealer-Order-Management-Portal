from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.orders.models import Order

from .models import Shipment
from .picking import require_picking_role
from .shipping import dispatch_order, update_delivery


@login_required
def shipment_list(request):
    require_picking_role(request.user)
    return render(request, "dispatch/shipment_list.html", {
        "shipments": sorted(
            Shipment.objects.select_related("order__customer")[:200],
            key=lambda s: (not s.is_delayed, s.expected_date or date.max),
        ),
    })


@login_required
@require_POST
def dispatch_view(request, pk):
    require_picking_role(request.user)
    order = get_object_or_404(Order, pk=pk)
    try:
        shipment = dispatch_order(order.pk, request.POST.get("transporter", ""),
                                  request.POST.get("tracking_number", ""), request.user)
    except ValidationError as problem:
        for message in problem.messages:
            messages.error(request, message)
        return redirect("dispatch:packing_list", pk=order.pk)
    log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
               target=f"{order.order_number} dispatched as {shipment.shipment_number}")
    messages.success(request, f"Dispatched as {shipment.shipment_number}.")
    return redirect("dispatch:shipments")


@login_required
@require_POST
def delivery_view(request, pk):
    require_picking_role(request.user)
    shipment = get_object_or_404(Shipment, pk=pk)
    try:
        update_delivery(shipment.pk, request.POST.get("action", ""), request.user,
                        request.POST.get("reason", ""))
    except ValidationError as problem:
        for message in problem.messages:
            messages.error(request, message)
    else:
        messages.success(request, "Delivery status updated.")
    return redirect("dispatch:shipments")
