from django import forms

from .files import check_upload
from .models import Document


class DocumentUploadForm(forms.Form):
    document_type = forms.ChoiceField(
        choices=Document.Type.choices,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    file = forms.FileField(
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        check_upload(uploaded)  # raises a clear error if the file is not allowed
        return uploaded
