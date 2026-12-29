from django import forms

from apps.network.models import Customer


class PriceCheckForm(forms.Form):
    customer = forms.ModelChoiceField(
        queryset=Customer.objects.filter(status=Customer.Status.APPROVED).select_related("user"),
        required=False,
        empty_label="Retail (no account)",
    )
    quantity = forms.IntegerField(min_value=1, initial=1)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control"
