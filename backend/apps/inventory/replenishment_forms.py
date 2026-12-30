from django import forms


class ReplenishmentForm(forms.Form):
    quantity = forms.IntegerField(min_value=1)
    note = forms.CharField(required=False, max_length=255,
                           help_text="For example the supplier name or expected date")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control focus-glow"
