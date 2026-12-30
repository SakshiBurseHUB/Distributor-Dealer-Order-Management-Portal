from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.network.models import Customer

from .draft_forms import DraftItemForm
from .draft_services import remove_draft_item, set_draft_item
from .models import Order, OrderItem, OrderStatus
from .rules import can_move
from .services import create_order

BUYER_ROLES = (Role.DEALER, Role.DISTRIBUTOR)


def buyer_customer(user):
    """The distributor or dealer account of a buying user, or None."""
    if user.role not in BUYER_ROLES:
        return None
    try:
        return user.customer
    except Customer.DoesNotExist:
        return None


def visible_orders(user):
    """Company admins see every order. Buyers see only their own."""
    if user.has_role(Role.COMPANY_ADMIN):
        return Order.objects.all()
    customer = buyer_customer(user)
    return Order.objects.filter(customer=customer) if customer else Order.objects.none()


def _is_owner(user, order):
    customer = buyer_customer(user)
    return customer is not None and customer.pk == order.customer_id


@login_required
def order_list(request):
    if buyer_customer(request.user) is None and not request.user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied
    return render(request, "orders/order_list.html", {
        "orders": visible_orders(request.user).select_related("customer")[:100],
        "can_start": buyer_customer(request.user) is not None,
    })


@login_required
@require_POST
def order_new(request):
    customer = buyer_customer(request.user)
    if customer is None:
        raise PermissionDenied
    if customer.status != Customer.Status.APPROVED:
        messages.error(request, "Your account must be approved before you can order.")
        return redirect("orders:list")
    order = create_order(customer, request.user)
    messages.success(request, f"Draft {order.order_number} created.")
    return redirect("orders:detail", pk=order.pk)


@login_required
def order_detail(request, pk):
    order = get_object_or_404(visible_orders(request.user), pk=pk)
    return render(request, "orders/order_detail.html", {
        "order": order,
        "items": order.items.select_related("product"),
        "history": order.history.select_related("changed_by"),
        "form": DraftItemForm(),
        "editable": order.status == OrderStatus.DRAFT and _is_owner(request.user, order),
        "can_cancel": can_move(order.status, OrderStatus.CANCELLED) and (
            _is_owner(request.user, order) or request.user.has_role(Role.COMPANY_ADMIN)),
        "can_withdraw": order.status == OrderStatus.PENDING_APPROVAL and _is_owner(request.user, order),
        "can_decide": request.user.has_role(Role.COMPANY_ADMIN) and order.status in (
            OrderStatus.PENDING_APPROVAL, OrderStatus.ON_HOLD),
    })


@login_required
@require_POST
def order_add_item(request, pk):
    order = get_object_or_404(visible_orders(request.user), pk=pk)
    if not _is_owner(request.user, order):
        raise PermissionDenied
    form = DraftItemForm(request.POST)
    if form.is_valid():
        try:
            set_draft_item(order.pk, form.cleaned_data["product"], form.cleaned_data["quantity"])
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            messages.success(request, "Product added to the draft.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("orders:detail", pk=order.pk)


@login_required
@require_POST
def order_update_item(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related("order", "product"), pk=pk)
    order = get_object_or_404(visible_orders(request.user), pk=item.order_id)
    if not _is_owner(request.user, order):
        raise PermissionDenied
    raw = request.POST.get("quantity", "").strip()
    if not raw.isdigit() or int(raw) < 1:
        messages.error(request, "Enter a whole number, 1 or more.")
    else:
        try:
            set_draft_item(order.pk, item.product, int(raw))
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            messages.success(request, "Quantity updated.")
    return redirect("orders:detail", pk=order.pk)


@login_required
@require_POST
def order_remove_item(request, pk):
    item = get_object_or_404(OrderItem.objects.select_related("order"), pk=pk)
    order = get_object_or_404(visible_orders(request.user), pk=item.order_id)
    if not _is_owner(request.user, order):
        raise PermissionDenied
    try:
        remove_draft_item(item.pk)
    except ValidationError as problem:
        messages.error(request, problem.messages[0])
    else:
        log_action(AuditLog.Action.DELETE, user=request.user, request=request,
                   target=f"Removed {item.product.sku} from {order.order_number}")
        messages.success(request, "Product removed from the draft.")
    return redirect("orders:detail", pk=order.pk)
