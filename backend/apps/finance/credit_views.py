from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action

from .credit_services import issue_credit_note
from .models import Invoice
from .views import require_finance


@login_required
@require_POST
def add_credit_note(request, pk):
    require_finance(request.user)
    invoice = get_object_or_404(Invoice, pk=pk)
    try:
        note = issue_credit_note(invoice.pk, request.POST.get("amount", "0"),
                                 request.POST.get("reason", ""), request.user)
    except (ValidationError, ValueError, TypeError) as problem:
        message = problem.messages[0] if isinstance(problem, ValidationError) else "Enter a valid amount."
        messages.error(request, message)
    else:
        log_action(AuditLog.Action.CREATE, user=request.user, request=request,
                   target=f"Credit note {note.credit_note_number} for {invoice.invoice_number}")
        messages.success(request, f"Credit note {note.credit_note_number} issued for {note.amount}.")
    return redirect("finance:invoice_payments", pk=invoice.pk)
