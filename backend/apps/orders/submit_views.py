from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action

from .draft_views import _is_owner, visible_orders
from .submit_services import submit_order


@login_required
@require_POST
def order_submit(request, pk):
    order = get_object_or_404(visible_orders(request.user), pk=pk)
    if not _is_owner(request.user, order):
        raise PermissionDenied
    try:
        problems = submit_order(order.pk, request.user)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
        return redirect("orders:detail", pk=order.pk)
    if problems:
        for problem in problems:
            messages.error(request, problem)
        return redirect("orders:detail", pk=order.pk)
    log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
               target=f"Order {order.order_number} placed")
    messages.success(request, "Order placed. It is waiting for company approval.")
    return redirect("orders:detail", pk=order.pk)
