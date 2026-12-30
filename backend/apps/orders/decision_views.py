from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .decision_services import approve_order, hold_order, reject_order, resume_order
from .models import Order


@login_required
@require_POST
def order_decision(request, pk):
    if not request.user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied
    order = get_object_or_404(Order, pk=pk)
    action = request.POST.get("action", "")
    reason = request.POST.get("reason", "")
    actions = {
        "approve": lambda: approve_order(order.pk, request.user),
        "reject": lambda: reject_order(order.pk, request.user, reason),
        "hold": lambda: hold_order(order.pk, request.user, reason),
        "resume": lambda: resume_order(order.pk, request.user),
    }
    run = actions.get(action)
    if run is None:
        messages.error(request, "Choose a valid action.")
    else:
        try:
            updated = run()
        except ValidationError as problem:
            for message in problem.messages:
                messages.error(request, message)
        else:
            log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                       target=f"Order {order.order_number}: {action}")
            messages.success(request, f"Order is now {updated.get_status_display()}.")
    return redirect("orders:detail", pk=order.pk)
