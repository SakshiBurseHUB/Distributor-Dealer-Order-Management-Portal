from django import forms

from apps.network.models import Customer

from .models import PriceRule


class PriceRuleForm(forms.Form):
    SCOPES = [
        ("DISTRIBUTOR", "All distributors"),
        ("DEALER", "All dealers"),
        ("CUSTOMER", "One customer"),
    ]

    scope = forms.ChoiceField(choices=SCOPES)
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.filter(status=Customer.Status.APPROVED).select_related("user"),
        required=False,
        empty_label="Choose a customer (only for One customer)",
    )
    price = forms.DecimalField(max_digits=12, decimal_places=2, min_value=0)
    valid_from = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    valid_to = forms.DateField(
        required=False, widget=forms.DateInput(attrs={"type": "date"}),
        help_text="Leave empty for no end date",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"

    def clean(self):
        data = super().clean()
        if data.get("scope") == "CUSTOMER" and not data.get("customer"):
            self.add_error("customer", "Choose a customer for this price.")
        start, end = data.get("valid_from"), data.get("valid_to")
        if start and end and end < start:
            raise forms.ValidationError("The end date cannot be before the start date.")
        return data

    def build(self, product):
        data = self.cleaned_data
        if data["scope"] == "CUSTOMER":
            return PriceRule(product=product, customer=data["customer"], customer_type="",
                             price=data["price"], valid_from=data["valid_from"],
                             valid_to=data.get("valid_to"))
        return PriceRule(product=product, customer=None, customer_type=data["scope"],
                         price=data["price"], valid_from=data["valid_from"],
                         valid_to=data.get("valid_to"))
