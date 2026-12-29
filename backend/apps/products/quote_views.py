from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, render

from .extra_views import require_admin
from .models import Product
from .quote_forms import PriceCheckForm
from .quotes import quote_price


@login_required
def price_check(request, pk):
    """Admin tool: show what a customer would pay for a quantity."""
    require_admin(request.user)
    product = get_object_or_404(Product.objects.select_related("category"), pk=pk)
    form = PriceCheckForm(request.GET or None)
    quote, error = None, None
    if form.is_valid():
        try:
            quote = quote_price(product, form.cleaned_data["customer"],
                                form.cleaned_data["quantity"])
        except ValidationError as problem:
            error = problem.messages[0]
    return render(request, "products/price_check.html", {
        "product": product, "form": form, "quote": quote, "error": error,
    })
