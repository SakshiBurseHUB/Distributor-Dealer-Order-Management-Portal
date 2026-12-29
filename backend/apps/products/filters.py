"""Search, filter and sort rules for the product list."""

from django import forms
from django.db.models import Q

from .models import Category, Product


class ProductFilterForm(forms.Form):
    STATUS_CHOICES = [("", "All statuses"), ("active", "Active"), ("discontinued", "Discontinued")]
    SORT_CHOICES = [
        ("name", "Name A-Z"),
        ("-name", "Name Z-A"),
        ("sku", "SKU"),
        ("standard_price", "Price: low to high"),
        ("-standard_price", "Price: high to low"),
    ]

    q = forms.CharField(required=False, max_length=100)
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(), required=False, empty_label="All categories"
    )
    unit = forms.ChoiceField(
        choices=[("", "All units")] + list(Product.Unit.choices), required=False
    )
    gst_percent = forms.ChoiceField(
        choices=[("", "All GST rates")]
        + [(str(value), label) for value, label in Product.GstRate.choices],
        required=False,
    )
    status = forms.ChoiceField(choices=STATUS_CHOICES, required=False)
    min_price = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)
    max_price = forms.DecimalField(required=False, min_value=0, max_digits=12, decimal_places=2)
    sort = forms.ChoiceField(choices=SORT_CHOICES, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        placeholders = {"q": "Search SKU, name or barcode", "min_price": "Min price",
                        "max_price": "Max price"}
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"
                if name in placeholders:
                    field.widget.attrs["placeholder"] = placeholders[name]

    def clean(self):
        data = super().clean()
        low, high = data.get("min_price"), data.get("max_price")
        if low is not None and high is not None and low > high:
            raise forms.ValidationError("Minimum price cannot be more than maximum price.")
        return data


def apply_filters(rows, data):
    """Narrow and sort the rows using the cleaned form data."""
    query = (data.get("q") or "").strip()
    if query:
        rows = rows.filter(
            Q(sku__icontains=query) | Q(name__icontains=query) | Q(barcode__icontains=query)
        )
    if data.get("category"):
        rows = rows.filter(category=data["category"])
    if data.get("unit"):
        rows = rows.filter(unit=data["unit"])
    if data.get("gst_percent"):
        rows = rows.filter(gst_percent=int(data["gst_percent"]))
    if data.get("status") == "active":
        rows = rows.filter(is_active=True)
    elif data.get("status") == "discontinued":
        rows = rows.filter(is_active=False)
    if data.get("min_price") is not None:
        rows = rows.filter(standard_price__gte=data["min_price"])
    if data.get("max_price") is not None:
        rows = rows.filter(standard_price__lte=data["max_price"])
    return rows.order_by(data.get("sort") or "name", "pk")
