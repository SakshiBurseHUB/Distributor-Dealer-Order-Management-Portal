"""Checks and private storage for uploaded documents."""

import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

MAX_SIZE = 5 * 1024 * 1024  # 5 MB

# The first bytes ("magic numbers") that every real file of this type starts with
SIGNATURES = {
    ".pdf": (b"%PDF-",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}
CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
}


def check_upload(uploaded):
    """Raise ValidationError if the file is not an allowed type and size."""
    ext = Path(uploaded.name).suffix.lower()
    if ext not in SIGNATURES:
        raise ValidationError("Only PDF, JPG or PNG files are allowed.")
    if uploaded.size > MAX_SIZE:
        raise ValidationError("The file is larger than 5 MB.")
    head = uploaded.read(8)
    uploaded.seek(0)
    # A renamed program fails here, because its first bytes do not match
    if not any(head.startswith(sig) for sig in SIGNATURES[ext]):
        raise ValidationError("The file content does not match its extension.")
    return ext


def save_private_file(uploaded, customer_pk, ext):
    """Save the file under a random name in the private folder."""
    folder = Path(settings.DOCUMENT_ROOT) / str(customer_pk)
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = uuid.uuid4().hex + ext
    with (folder / stored_name).open("wb") as target:
        for chunk in uploaded.chunks():
            target.write(chunk)
    return stored_name


def private_path(document):
    return Path(settings.DOCUMENT_ROOT) / str(document.customer_id) / document.stored_name
