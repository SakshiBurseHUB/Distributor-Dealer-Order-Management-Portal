from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import get_object_or_404, redirect, render

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .credit import set_credit_limit
from .credit_forms import CreditLimitForm
from .models import Customer


@login_required
def credit_limit_view(request, pk):
    """Only the company admin can change a credit limit."""
    if not request.user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied
    customer = get_object_or_404(Customer, pk=pk)
    detail_name = ("network:distributor_detail"
                   if customer.customer_type == Customer.Type.DISTRIBUTOR
                   else "network:dealer_detail")

    if request.method == "POST":
        form = CreditLimitForm(request.POST)
        if form.is_valid():
            try:
                customer = set_credit_limit(customer.pk, form.cleaned_data["credit_limit"])
            except ValidationError as error:
                messages.error(request, error.messages[0])
            else:
                log_action(AuditLog.Action.UPDATE, user=request.user,
                           target=f"Credit limit of {customer.code} set to {customer.credit_limit}",
                           request=request)
                messages.success(request, f"Credit limit updated to {customer.credit_limit}.")
                return redirect(detail_name, pk=customer.pk)
    else:
        form = CreditLimitForm(initial={"credit_limit": customer.credit_limit})

    return render(request, "network/credit_limit.html", {
        "customer": customer, "form": form, "detail_name": detail_name,
    })
