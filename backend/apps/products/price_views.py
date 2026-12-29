from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from apps.core.models import AuditLog
from apps.core.services import log_action

from .extra_views import require_admin, show_form_errors
from .models import PriceRule, Product
from .price_forms import PriceRuleForm


@login_required
@require_POST
def add_price_rule(request, pk):
    require_admin(request.user)
    product = get_object_or_404(Product, pk=pk)
    form = PriceRuleForm(request.POST)
    if form.is_valid():
        try:
            rule = form.build(product)
            rule.save()
        except IntegrityError:
            messages.error(request, "This price rule is not valid.")
        else:
            log_action(AuditLog.Action.CREATE, user=request.user,
                       target=f"Price for {product.sku}: {rule.price}", request=request)
            messages.success(request, "Price saved.")
    else:
        show_form_errors(request, form)
    return redirect("products:product_detail", pk=product.pk)


@login_required
@require_POST
def delete_price_rule(request, pk):
    require_admin(request.user)
    rule = get_object_or_404(PriceRule, pk=pk)
    product_pk = rule.product_id
    rule.delete()
    log_action(AuditLog.Action.DELETE, user=request.user,
               target=f"Price rule removed from product {product_pk}", request=request)
    messages.success(request, "Price removed.")
    return redirect("products:product_detail", pk=product_pk)
