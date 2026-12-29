from pathlib import Path

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.models import AuditLog
from apps.core.services import log_action

from .extra_forms import ImageUploadForm, SpecificationForm
from .discount_forms import QuantityDiscountForm
from .price_forms import PriceRuleForm
from .files import CONTENT_TYPES, check_image, image_path, save_image
from .models import Product, ProductImage, ProductSpecification


def require_admin(user):
    if not user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied


def show_form_errors(request, form):
    for errors in form.errors.values():
        for error in errors:
            messages.error(request, error)


@login_required
def product_detail(request, pk):
    require_admin(request.user)
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    return render(request, "products/product_detail.html", {
        "product": product,
        "images": product.images.all(),
        "specs": product.specifications.all(),
        "image_form": ImageUploadForm(),
        "spec_form": SpecificationForm(),
        "rules": product.price_rules.select_related("customer"),
        "price_form": PriceRuleForm(),
        "discounts": product.quantity_discounts.all(),
        "discount_form": QuantityDiscountForm(),
    })


@login_required
@require_POST
def add_image(request, pk):
    require_admin(request.user)
    product = get_object_or_404(Product, pk=pk)
    form = ImageUploadForm(request.POST, request.FILES)
    if form.is_valid():
        upload = form.cleaned_data["file"]
        ext = Path(upload.name).suffix.lower()
        stored = save_image(upload, product.pk, ext)
        ProductImage.objects.create(
            product=product, stored_name=stored,
            original_name=Path(upload.name).name[:255],
            content_type=CONTENT_TYPES[ext], size=upload.size,
        )
        log_action(AuditLog.Action.CREATE, user=request.user,
                   target=f"Image added to {product.sku}", request=request)
        messages.success(request, "Image added.")
    else:
        show_form_errors(request, form)
    return redirect("products:product_detail", pk=product.pk)


@login_required
def view_image(request, pk):
    require_admin(request.user)
    image = get_object_or_404(ProductImage, pk=pk)
    path = image_path(image)
    if not path.is_file():
        raise Http404("Image not found.")
    return FileResponse(path.open("rb"), content_type=image.content_type)


@login_required
@require_POST
def delete_image(request, pk):
    require_admin(request.user)
    image = get_object_or_404(ProductImage, pk=pk)
    product_pk = image.product_id
    path = image_path(image)
    image.delete()
    path.unlink(missing_ok=True)  # remove the file too
    log_action(AuditLog.Action.DELETE, user=request.user,
               target=f"Image {image.original_name} removed", request=request)
    messages.success(request, "Image removed.")
    return redirect("products:product_detail", pk=product_pk)


@login_required
@require_POST
def add_specification(request, pk):
    require_admin(request.user)
    product = get_object_or_404(Product, pk=pk)
    form = SpecificationForm(
        request.POST, instance=ProductSpecification(product=product)
    )
    if form.is_valid():
        form.save()
        messages.success(request, "Specification added.")
    else:
        show_form_errors(request, form)
    return redirect("products:product_detail", pk=product.pk)


@login_required
@require_POST
def delete_specification(request, pk):
    require_admin(request.user)
    spec = get_object_or_404(ProductSpecification, pk=pk)
    product_pk = spec.product_id
    spec.delete()
    messages.success(request, "Specification removed.")
    return redirect("products:product_detail", pk=product_pk)
