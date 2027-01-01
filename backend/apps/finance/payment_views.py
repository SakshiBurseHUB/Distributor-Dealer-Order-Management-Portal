from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action

from .models import Invoice
from .payment_forms import PaymentForm
from .payment_services import record_payment
from .views import require_finance


@login_required
def invoice_payments(request, pk):
    require_finance(request.user)
    invoice = get_object_or_404(Invoice.objects.select_related("order"), pk=pk)
    return render(request, "finance/invoice_payments.html", {
        "invoice": invoice,
        "payments": invoice.payments.select_related("recorded_by"),
        "form": PaymentForm(),
        "credit_notes": invoice.credit_notes.select_related("issued_by"),
    })


@login_required
@require_POST
def add_payment(request, pk):
    require_finance(request.user)
    invoice = get_object_or_404(Invoice, pk=pk)
    form = PaymentForm(request.POST)
    if form.is_valid():
        try:
            payment = record_payment(
                invoice.pk, form.cleaned_data["amount"], form.cleaned_data["method"],
                form.cleaned_data["reference"], form.cleaned_data["paid_on"], request.user,
            )
        except ValidationError as problem:
            messages.error(request, problem.messages[0])
        else:
            log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                       target=f"Payment {payment.amount} for {invoice.invoice_number}")
            messages.success(request, f"Payment of {payment.amount} recorded.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("finance:invoice_payments", pk=invoice.pk)


@login_required
def overdue_list(request):
    require_finance(request.user)
    today = timezone.localdate()
    rows = [
        invoice for invoice in
        Invoice.objects.filter(due_date__lt=today).select_related("order__customer")
        if invoice.balance_due > 0
    ]
    return render(request, "finance/overdue.html", {"invoices": rows, "today": today})
