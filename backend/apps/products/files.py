"""Checks and storage for product photos."""

import uuid
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 2 * 1024 * 1024  # 2 MB

SIGNATURES = {
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
}
CONTENT_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def check_image(uploaded):
    """Raise ValidationError unless the file is a real JPG or PNG under 2 MB."""
    ext = Path(uploaded.name).suffix.lower()
    if ext not in SIGNATURES:
        raise ValidationError("Only JPG or PNG images are allowed.")
    if uploaded.size > MAX_IMAGE_SIZE:
        raise ValidationError("The image is larger than 2 MB.")
    head = uploaded.read(8)
    uploaded.seek(0)
    if not any(head.startswith(sig) for sig in SIGNATURES[ext]):
        raise ValidationError("The file content does not match its extension.")
    return ext


def save_image(uploaded, product_pk, ext):
    folder = Path(settings.PRODUCT_IMAGE_ROOT) / str(product_pk)
    folder.mkdir(parents=True, exist_ok=True)
    stored_name = uuid.uuid4().hex + ext
    with (folder / stored_name).open("wb") as target:
        for chunk in uploaded.chunks():
            target.write(chunk)
    return stored_name


def image_path(image):
    return Path(settings.PRODUCT_IMAGE_ROOT) / str(image.product_id) / image.stored_name
