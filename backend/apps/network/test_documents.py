import shutil
import tempfile
from pathlib import Path

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import Customer, Document

PASSWORD = "Test@Pass2026"  # dummy password for tests
PDF = b"%PDF-1.4 sample content"
FAKE_PROGRAM = b"MZ\x90\x00 this is a program, not a PDF"


class DocumentTests(TestCase):
    def setUp(self):
        # Use a temporary private folder, so tests never touch real files
        self.temp_dir = tempfile.mkdtemp()
        self.override = override_settings(DOCUMENT_ROOT=self.temp_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.temp_dir, True)

        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.distributor = self.make_distributor("amit@example.com", "Shree Electricals")
        self.other = self.make_distributor("other@example.com", "Other Co")
        self.upload_url = reverse("network:documents", args=[self.distributor.pk])

    def make_distributor(self, email, company):
        user = User.objects.create_user(
            email=email, password=PASSWORD, full_name=company, role=Role.DISTRIBUTOR,
        )
        return Customer.objects.create(
            user=user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name=company, status=Customer.Status.APPROVED,
            created_by=self.admin,
        )

    def upload(self, content=PDF, name="gst.pdf"):
        self.client.force_login(self.distributor.user)
        file = SimpleUploadedFile(name, content, content_type="application/pdf")
        return self.client.post(self.upload_url, {
            "document_type": "GST_CERTIFICATE", "file": file,
        })

    def first_document(self):
        return Document.objects.get()

    def test_valid_pdf_is_saved_privately(self):
        self.upload()
        document = self.first_document()
        self.assertEqual(document.original_name, "gst.pdf")
        self.assertNotEqual(document.stored_name, "gst.pdf")
        saved = Path(self.temp_dir) / str(self.distributor.pk) / document.stored_name
        self.assertTrue(saved.is_file())

    def test_program_renamed_as_pdf_is_rejected(self):
        self.upload(content=FAKE_PROGRAM, name="invoice.pdf")
        self.assertEqual(Document.objects.count(), 0)

    def test_unknown_extension_is_rejected(self):
        self.upload(name="script.exe")
        self.assertEqual(Document.objects.count(), 0)

    def test_admin_can_verify(self):
        self.upload()
        self.client.force_login(self.admin)
        url = reverse("network:document_review", args=[self.first_document().pk])
        self.client.post(url, {"action": "verify"})
        self.assertEqual(self.first_document().status, Document.Status.VERIFIED)
        self.assertEqual(self.first_document().reviewed_by, self.admin)

    def test_reject_needs_a_reason(self):
        self.upload()
        self.client.force_login(self.admin)
        url = reverse("network:document_review", args=[self.first_document().pk])
        self.client.post(url, {"action": "reject", "note": ""})
        self.assertEqual(self.first_document().status, Document.Status.PENDING)
        self.client.post(url, {"action": "reject", "note": "Blurred scan"})
        self.assertEqual(self.first_document().status, Document.Status.REJECTED)

    def test_distributor_cannot_review(self):
        self.upload()
        url = reverse("network:document_review", args=[self.first_document().pk])
        response = self.client.post(url, {"action": "verify"})
        self.assertEqual(response.status_code, 403)

    def test_owner_can_download(self):
        self.upload()
        url = reverse("network:document_download", args=[self.first_document().pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_can_download(self):
        self.upload()
        self.client.force_login(self.admin)
        url = reverse("network:document_download", args=[self.first_document().pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_other_distributor_cannot_download(self):
        self.upload()
        self.client.force_login(self.other.user)
        url = reverse("network:document_download", args=[self.first_document().pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_other_distributor_cannot_open_upload_page(self):
        self.client.force_login(self.other.user)
        self.assertEqual(self.client.get(self.upload_url).status_code, 404)
