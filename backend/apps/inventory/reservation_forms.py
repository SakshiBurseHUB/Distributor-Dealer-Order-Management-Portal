from django import forms


class ReservationForm(forms.Form):
    quantity = forms.IntegerField(min_value=1)
    reference = forms.CharField(required=False, max_length=60,
                                help_text="For example an order number")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control focus-glow"
