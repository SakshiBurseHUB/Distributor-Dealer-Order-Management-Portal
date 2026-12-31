from django import forms

from apps.network.files import check_upload


class ProofForm(forms.Form):
    received_by_name = forms.CharField(
        max_length=100, label="Received by (name)",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )
    file = forms.FileField(
        label="Signed proof (PDF, JPG or PNG, max 5 MB)",
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
    )

    def clean_file(self):
        uploaded = self.cleaned_data["file"]
        check_upload(uploaded)  # rejects renamed programs and oversize files
        return uploaded
