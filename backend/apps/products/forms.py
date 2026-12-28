from django import forms

from .models import Category, Product


class StyledModelForm(forms.ModelForm):
    """Gives every field the Bootstrap style used across the portal."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs["class"] = "form-check-input"
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control focus-glow"


class ProductForm(StyledModelForm):
    class Meta:
        model = Product
        fields = ["sku", "name", "barcode", "category", "description", "unit",
                  "minimum_order_quantity", "gst_percent", "standard_price", "is_active"]

    def clean_sku(self):
        return self.cleaned_data["sku"].strip().upper()

    def clean_barcode(self):
        # An empty barcode must be NULL, or two products without one would clash
        return self.cleaned_data.get("barcode") or None


class CategoryForm(StyledModelForm):
    class Meta:
        model = Category
        fields = ["name", "parent"]

    def clean(self):
        data = super().clean()
        name = (data.get("name") or "").strip()
        parent = data.get("parent")
        if name:
            clash = Category.objects.filter(name__iexact=name, parent=parent)
            if self.instance.pk:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise forms.ValidationError("This category already exists under the same parent.")
        return data
