from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render

from apps.core.models import AuditLog
from apps.core.services import log_action
from apps.network.files import CONTENT_TYPES
from apps.orders.models import OrderStatus

from .files import proof_path, save_proof
from .models import ProofOfDelivery, Shipment
from .picking import require_picking_role
from .proof_forms import ProofForm


@login_required
def challan(request, pk):
    require_picking_role(request.user)
    shipment = get_object_or_404(Shipment.objects.select_related("order__customer"), pk=pk)
    return render(request, "dispatch/challan.html", {
        "shipment": shipment,
        "order": shipment.order,
        "items": shipment.order.items.select_related("product"),
    })


@login_required
def proof_page(request, pk):
    require_picking_role(request.user)
    shipment = get_object_or_404(Shipment.objects.select_related("order__customer"), pk=pk)
    if request.method == "POST":
        return _save_proof(request, shipment)
    return render(request, "dispatch/proof.html", {
        "shipment": shipment,
        "proof": ProofOfDelivery.objects.filter(shipment=shipment).first(),
        "form": ProofForm(),
    })


def _save_proof(request, shipment):
    if ProofOfDelivery.objects.filter(shipment=shipment).exists():
        messages.error(request, "A proof of delivery is already uploaded for this shipment.")
        return redirect("dispatch:proof", pk=shipment.pk)
    if shipment.status not in (OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED):
        messages.error(request, "The proof can be uploaded when the goods are in transit or delivered.")
        return redirect("dispatch:proof", pk=shipment.pk)
    form = ProofForm(request.POST, request.FILES)
    if not form.is_valid():
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
        return redirect("dispatch:proof", pk=shipment.pk)

    upload = form.cleaned_data["file"]
    ext = Path(upload.name).suffix.lower()
    stored = save_proof(upload, shipment.pk, ext)
    proof = ProofOfDelivery.objects.create(
        shipment=shipment, received_by_name=form.cleaned_data["received_by_name"].strip(),
        stored_name=stored, original_name=Path(upload.name).name[:255],
        content_type=CONTENT_TYPES[ext], size=upload.size, uploaded_by=request.user,
    )
    log_action(AuditLog.Action.CREATE, user=request.user, request=request,
               target=f"Proof of delivery for {shipment.shipment_number}")
    messages.success(request, f"Proof saved (received by {proof.received_by_name}).")
    return redirect("dispatch:proof", pk=shipment.pk)


@login_required
def proof_file(request, pk):
    require_picking_role(request.user)
    proof = get_object_or_404(ProofOfDelivery, pk=pk)
    path = proof_path(proof)
    if not path.is_file():
        raise Http404("Proof file not found.")
    return FileResponse(path.open("rb"), content_type=proof.content_type)
