from decimal import Decimal

from django import forms


class CreditLimitForm(forms.Form):
    credit_limit = forms.DecimalField(
        label="Credit limit (INR)",
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.00"),
        widget=forms.NumberInput(attrs={"class": "form-control focus-glow", "step": "0.01"}),
    )
