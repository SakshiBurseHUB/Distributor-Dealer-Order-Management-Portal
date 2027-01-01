from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.shortcuts import get_object_or_404

from apps.accounts.models import Role

from .models import Invoice
from .pdf import build_invoice_pdf
from .views import FINANCE_ROLES

BUYER_ROLES = (Role.DEALER, Role.DISTRIBUTOR)


def can_download(user, invoice):
    """Finance staff can download any invoice. A buyer can download only their own."""
    if user.role in FINANCE_ROLES:
        return True
    return user.role in BUYER_ROLES and invoice.order.customer.user_id == user.pk


@login_required
def invoice_pdf(request, pk):
    invoice = get_object_or_404(Invoice.objects.select_related("order__customer"), pk=pk)
    if not can_download(request.user, invoice):
        raise PermissionDenied
    response = HttpResponse(build_invoice_pdf(invoice), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{invoice.invoice_number}.pdf"'
    return response
