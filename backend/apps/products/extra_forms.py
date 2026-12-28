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
