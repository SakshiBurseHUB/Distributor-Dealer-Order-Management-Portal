from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action

from .discount_forms import QuantityDiscountForm
from .extra_views import require_admin, show_form_errors
from .models import Product, QuantityDiscount


@login_required
@require_POST
def add_discount(request, pk):
    require_admin(request.user)
    product = get_object_or_404(Product, pk=pk)
    form = QuantityDiscountForm(request.POST)
    if form.is_valid():
        try:
            discount = form.build(product)
            discount.save()
        except IntegrityError:
            messages.error(request, "This discount is not valid.")
        else:
            log_action(AuditLog.Action.CREATE, user=request.user,
                       target=f"Discount for {product.sku}: {discount.discount_percent}%",
                       request=request)
            messages.success(request, "Discount saved.")
    else:
        show_form_errors(request, form)
    return redirect("products:product_detail", pk=product.pk)


@login_required
@require_POST
def delete_discount(request, pk):
    require_admin(request.user)
    discount = get_object_or_404(QuantityDiscount, pk=pk)
    product_pk = discount.product_id
    discount.delete()
    log_action(AuditLog.Action.DELETE, user=request.user,
               target=f"Quantity discount removed from product {product_pk}", request=request)
    messages.success(request, "Discount removed.")
    return redirect("products:product_detail", pk=product_pk)
