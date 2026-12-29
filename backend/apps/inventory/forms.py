from django import forms

from apps.products.models import Product

from .models import Warehouse


class StyledForm(forms.Form):
    def style_fields(self):
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control focus-glow"


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ["code", "name", "address", "city", "state", "manager", "is_active"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = "form-control focus-glow"

    def clean_code(self):
        return self.cleaned_data["code"].strip().upper()


class StockRowForm(StyledForm):
    """Add a product to a warehouse. Products already stocked there are hidden."""

    product = forms.ModelChoiceField(queryset=Product.objects.none())
    reorder_level = forms.IntegerField(min_value=0, initial=0)

    def __init__(self, *args, warehouse=None, **kwargs):
        super().__init__(*args, **kwargs)
        already_stocked = warehouse.stock_items.values_list("product_id", flat=True) if warehouse else []
        self.fields["product"].queryset = (
            Product.objects.filter(is_active=True).exclude(pk__in=already_stocked)
        )
        self.style_fields()
