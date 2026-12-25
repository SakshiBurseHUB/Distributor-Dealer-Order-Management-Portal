from django import forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

from apps.accounts.models import User, phone_validator

from .models import Customer, gst_validator

pincode_validator = RegexValidator(r"^[1-9]\d{5}$", "Enter a 6-digit PIN code.")


class DistributorForm(forms.Form):
    company_name = forms.CharField(max_length=200)
    gst_number = forms.CharField(label="GST number", max_length=15)
    contact_person = forms.CharField(max_length=150)
    email = forms.EmailField()
    phone = forms.CharField(max_length=15, validators=[phone_validator])
    password1 = forms.CharField(
        label="Temporary password", strip=False, widget=forms.PasswordInput
    )
    password2 = forms.CharField(
        label="Confirm password", strip=False, widget=forms.PasswordInput
    )
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 2}))
    city = forms.CharField(max_length=100)
    state = forms.CharField(max_length=100)
    pincode = forms.CharField(
        label="PIN code", max_length=6, validators=[pincode_validator]
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control focus-glow"

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("This email is already registered.")
        return email

    def clean_gst_number(self):
        gst = self.cleaned_data["gst_number"].upper()
        gst_validator(gst)
        if Customer.objects.filter(gst_number=gst).exists():
            raise ValidationError("This GST number is already registered.")
        return gst

    def clean(self):
        data = super().clean()
        password = data.get("password1")
        if password and password != data.get("password2"):
            self.add_error("password2", "Passwords do not match.")
        elif password:
            person = User(email=data.get("email", ""),
                          full_name=data.get("contact_person", ""))
            try:
                validate_password(password, user=person)
            except ValidationError as error:
                self.add_error("password1", error)
        return data


class DealerForm(DistributorForm):
    """Same fields as a distributor, but GST is optional for a dealer."""

    gst_number = forms.CharField(
        label="GST number", max_length=15, required=False,
        widget=forms.TextInput(attrs={"class": "form-control focus-glow"}),
    )

    def clean_gst_number(self):
        if not self.cleaned_data["gst_number"]:
            return ""
        return super().clean_gst_number()
