from django import forms

from .models import StockMovement


class StockMovementForm(forms.Form):
    movement_type = forms.ChoiceField(choices=StockMovement.Type.choices)
    quantity = forms.IntegerField(
        help_text="For an adjustment, use a minus sign to reduce stock, for example -3.",
    )
    reference = forms.CharField(required=False, max_length=60,
                                help_text="For example a supplier bill or dispatch number")
    note = forms.CharField(required=False, max_length=255)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs["class"] = "form-select"
            else:
                field.widget.attrs["class"] = "form-control focus-glow"

    def clean(self):
        data = super().clean()
        kind, quantity = data.get("movement_type"), data.get("quantity")
        if quantity is None:
            return data
        if kind in (StockMovement.Type.IN, StockMovement.Type.OUT) and quantity <= 0:
            self.add_error("quantity", "Enter a number greater than 0.")
        if kind == StockMovement.Type.ADJUST and quantity == 0:
            self.add_error("quantity", "An adjustment cannot be 0.")
        return data
