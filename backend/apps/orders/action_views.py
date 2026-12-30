from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .action_services import cancel_order, withdraw_order
from .draft_views import _is_owner, visible_orders


@login_required
@require_POST
def order_cancel(request, pk):
    order = get_object_or_404(visible_orders(request.user), pk=pk)
    if not (_is_owner(request.user, order) or request.user.has_role(Role.COMPANY_ADMIN)):
        raise PermissionDenied
    try:
        cancel_order(order.pk, request.user, request.POST.get("reason", ""))
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        log_action(AuditLog.Action.UPDATE, user=request.user, request=request,
                   target=f"Order {order.order_number} cancelled")
        messages.success(request, "Order cancelled.")
    return redirect("orders:detail", pk=order.pk)


@login_required
@require_POST
def order_withdraw(request, pk):
    order = get_object_or_404(visible_orders(request.user), pk=pk)
    if not _is_owner(request.user, order):
        raise PermissionDenied
    try:
        withdraw_order(order.pk, request.user)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        messages.success(request, "Order moved back to draft. You can change it now.")
    return redirect("orders:detail", pk=order.pk)
