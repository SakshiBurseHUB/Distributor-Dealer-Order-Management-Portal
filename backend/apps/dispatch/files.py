"""Private storage for proof-of-delivery files."""

import uuid
from pathlib import Path

from django.conf import settings


def save_proof(uploaded, shipment_pk, ext):
    folder = Path(settings.DELIVERY_PROOF_ROOT) / str(shipment_pk)
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = uuid.uuid4().hex + ext
    with (folder / stored_name).open("wb") as target:
        for chunk in uploaded.chunks():
            target.write(chunk)
    return stored_name


def proof_path(proof):
    return Path(settings.DELIVERY_PROOF_ROOT) / str(proof.shipment_id) / proof.stored_name
