import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import Category, Product, ProductImage, ProductSpecification, validate_barcode

PASSWORD = "Test@Pass2026"  # dummy password for tests
PNG = b"\x89PNG\r\n\x1a\n" + b"sample image data"


class ProductMediaTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.override = override_settings(PRODUCT_IMAGE_ROOT=self.temp_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.temp_dir, True)

        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(self.admin)
        category = Category.objects.create(name="Lighting")
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=category,
            standard_price=Decimal("85.00"),
        )

    def upload(self, content=PNG, name="bulb.png"):
        file = SimpleUploadedFile(name, content, content_type="image/png")
        return self.client.post(
            reverse("products:image_add", args=[self.product.pk]), {"file": file}
        )

    def test_valid_barcode_is_accepted(self):
        validate_barcode("4006381333931")  # no error

    def test_wrong_check_digit_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_barcode("4006381333932")

    def test_barcode_with_letters_is_rejected(self):
        with self.assertRaises(ValidationError):
            validate_barcode("40063ABC3931")

    def test_two_products_without_barcode_are_allowed(self):
        category = self.product.category
        Product.objects.create(sku="LED-12W", name="LED 12W", category=category,
                               standard_price=Decimal("99.00"))
        self.assertEqual(Product.objects.filter(barcode__isnull=True).count(), 2)

    def test_duplicate_barcode_is_rejected(self):
        self.product.barcode = "4006381333931"
        self.product.save()
        other = Product(sku="LED-12W", name="LED 12W", category=self.product.category,
                        standard_price=Decimal("99.00"), barcode="4006381333931")
        with self.assertRaises(IntegrityError), transaction.atomic():
            other.save()

    def test_valid_image_is_saved_privately(self):
        self.upload()
        image = ProductImage.objects.get()
        saved = Path(self.temp_dir) / str(self.product.pk) / image.stored_name
        self.assertTrue(saved.is_file())
        self.assertNotEqual(image.stored_name, "bulb.png")

    def test_fake_image_is_rejected(self):
        self.upload(content=b"just some text", name="photo.png")
        self.assertEqual(ProductImage.objects.count(), 0)

    def test_image_file_opens_for_admin(self):
        self.upload()
        image = ProductImage.objects.get()
        url = reverse("products:image_view", args=[image.pk])
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_distributor_cannot_open_image(self):
        self.upload()
        image = ProductImage.objects.get()
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        url = reverse("products:image_view", args=[image.pk])
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_delete_removes_image_and_file(self):
        self.upload()
        image = ProductImage.objects.get()
        saved = Path(self.temp_dir) / str(self.product.pk) / image.stored_name
        self.client.post(reverse("products:image_delete", args=[image.pk]))
        self.assertFalse(ProductImage.objects.exists())
        self.assertFalse(saved.exists())

    def test_duplicate_specification_name_is_rejected(self):
        url = reverse("products:spec_add", args=[self.product.pk])
        self.client.post(url, {"name": "Wattage", "value": "9 W"})
        self.client.post(url, {"name": "Wattage", "value": "12 W"})
        self.assertEqual(ProductSpecification.objects.count(), 1)
