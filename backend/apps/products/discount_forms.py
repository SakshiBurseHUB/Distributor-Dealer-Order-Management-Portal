from django import forms

from .models import QuantityDiscount


class QuantityDiscountForm(forms.Form):
    min_quantity = forms.IntegerField(min_value=1, label="Minimum quantity")
    discount_percent = forms.DecimalField(
        min_value=0, max_value=100, max_digits=5, decimal_places=2, label="Discount %",
    )
    valid_from = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    valid_to = forms.DateField(
        required=False, widget=forms.DateInput(attrs={"type": "date"}),
        help_text="Leave empty for no end date",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def clean(self):
        data = super().clean()
        start, end = data.get("valid_from"), data.get("valid_to")
        if start and end and end < start:
            raise forms.ValidationError("The end date cannot be before the start date.")
        return data

    def build(self, product):
        data = self.cleaned_data
        return QuantityDiscount(
            product=product, min_quantity=data["min_quantity"],
            discount_percent=data["discount_percent"],
            valid_from=data["valid_from"], valid_to=data.get("valid_to"),
        )
