from django import forms

from .files import check_image
from .forms import StyledModelForm
from .models import ProductSpecification


class ImageUploadForm(forms.Form):
    file = forms.FileField(widget=forms.ClearableFileInput(attrs={"class": "form-control"}))

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        check_image(uploaded)
        return uploaded


class SpecificationForm(StyledModelForm):
    class Meta:
        model = ProductSpecification
        fields = ["name", "value"]

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        # Check here, because the product is not a form field, so Django
        # cannot run the database's unique check and would crash instead
        clash = ProductSpecification.objects.filter(
            product=self.instance.product, name__iexact=name
        ).exclude(pk=self.instance.pk)
        if clash.exists():
            raise forms.ValidationError("This specification name is already used for this product.")
        return name