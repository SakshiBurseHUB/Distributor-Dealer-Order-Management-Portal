from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, render

from apps.accounts.models import Role

from .models import Invoice

FINANCE_ROLES = (Role.COMPANY_ADMIN, Role.FINANCE_MANAGER)


def require_finance(user):
    if user.role not in FINANCE_ROLES:
        raise PermissionDenied


@login_required
def invoice_list(request):
    require_finance(request.user)
    return render(request, "finance/invoice_list.html", {
        "invoices": Invoice.objects.select_related("order").all()[:200],
    })


@login_required
def invoice_detail(request, pk):
    require_finance(request.user)
    invoice = get_object_or_404(Invoice.objects.select_related("order"), pk=pk)
    return render(request, "finance/invoice_detail.html", {
        "invoice": invoice,
        "lines": invoice.lines.all(),
    })
