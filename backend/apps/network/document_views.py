from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .document_forms import DocumentUploadForm
from .files import CONTENT_TYPES, private_path, save_private_file
from .models import Customer, Document


def customer_for_documents(user, pk):
    """Admins see any distributor. A distributor sees only their own record."""
    distributors = Customer.objects.filter(customer_type=Customer.Type.DISTRIBUTOR)
    if user.has_role(Role.COMPANY_ADMIN):
        return get_object_or_404(distributors, pk=pk)
    if user.role == Role.DISTRIBUTOR:
        return get_object_or_404(distributors, pk=pk, user=user)
    raise PermissionDenied


@login_required
def documents_page(request, pk):
    customer = customer_for_documents(request.user, pk)
    is_admin = request.user.has_role(Role.COMPANY_ADMIN)

    if request.method == "POST":
        if is_admin:
            raise PermissionDenied  # only the distributor uploads
        form = DocumentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            upload = form.cleaned_data["file"]
            ext = Path(upload.name).suffix.lower()  # already checked by the form
            stored_name = save_private_file(upload, customer.pk, ext)
            document = Document.objects.create(
                customer=customer,
                document_type=form.cleaned_data["document_type"],
                original_name=Path(upload.name).name[:255],
                stored_name=stored_name,
                content_type=CONTENT_TYPES[ext],
                size=upload.size,
            )
            log_action(AuditLog.Action.CREATE, user=request.user,
                       target=f"Document: {document.original_name}", request=request)
            messages.success(request, "Document uploaded. It is waiting for review.")
            return redirect("network:documents", pk=customer.pk)
    else:
        form = DocumentUploadForm()

    return render(request, "network/documents.html", {
        "customer": customer,
        "documents": customer.documents.all(),
        "form": form,
        "is_admin": is_admin,
    })


@login_required
@require_POST
def review_document(request, pk):
    if not request.user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied
    document = get_object_or_404(Document.objects.select_related("customer"), pk=pk)
    action = request.POST.get("action", "")
    note = request.POST.get("note", "").strip()[:255]

    if action not in ("verify", "reject"):
        messages.error(request, "Choose Verify or Reject.")
    elif action == "reject" and not note:
        messages.error(request, "Please enter a reason to reject the document.")
    else:
        document.status = (Document.Status.VERIFIED if action == "verify"
                           else Document.Status.REJECTED)
        document.review_note = note
        document.reviewed_by = request.user
        document.reviewed_at = timezone.now()
        document.save(update_fields=["status", "review_note",
                                     "reviewed_by", "reviewed_at"])
        log_action(AuditLog.Action.UPDATE, user=request.user,
                   target=f"Document: {document.original_name} is {document.status}",
                   request=request)
        messages.success(request, f"Document marked as {document.get_status_display()}.")
    return redirect("network:documents", pk=document.customer_id)


@login_required
def download_document(request, pk):
    document = get_object_or_404(Document.objects.select_related("customer"), pk=pk)
    customer_for_documents(request.user, document.customer_id)  # permission check
    path = private_path(document)
    if not path.is_file():
        raise Http404("File not found.")
    return FileResponse(path.open("rb"), as_attachment=True,
                        filename=document.original_name,
                        content_type=document.content_type)


@login_required
def my_documents(request):
    customer = Customer.objects.filter(
        user=request.user, customer_type=Customer.Type.DISTRIBUTOR
    ).first()
    if customer is None:
        raise PermissionDenied
    return redirect("network:documents", pk=customer.pk)
