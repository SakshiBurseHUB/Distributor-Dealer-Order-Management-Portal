from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import Category, Product

PASSWORD = "Test@Pass2026"  # dummy password for tests


class ProductTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(self.admin)
        self.category = Category.objects.create(name="Lighting")

    def product_data(self, **changes):
        data = {
            "sku": "led-9w", "name": "LED Bulb 9W", "category": self.category.pk,
            "description": "", "unit": "PCS", "minimum_order_quantity": "1",
            "gst_percent": "18", "standard_price": "85.00", "is_active": "on",
        }
        data.update(changes)
        return data

    def test_admin_creates_product_with_upper_case_sku(self):
        self.client.post(reverse("products:product_add"), self.product_data())
        self.assertEqual(Product.objects.get().sku, "LED-9W")

    def test_duplicate_sku_is_rejected_in_any_case(self):
        self.client.post(reverse("products:product_add"), self.product_data())
        self.client.post(reverse("products:product_add"),
                         self.product_data(sku="Led-9w", name="Copy"))
        self.assertEqual(Product.objects.count(), 1)

    def test_bad_sku_is_rejected(self):
        self.client.post(reverse("products:product_add"),
                         self.product_data(sku="bad sku!"))
        self.assertEqual(Product.objects.count(), 0)

    def test_minimum_order_quantity_must_be_at_least_one(self):
        self.client.post(reverse("products:product_add"),
                         self.product_data(minimum_order_quantity="0"))
        self.assertEqual(Product.objects.count(), 0)

    def test_negative_price_is_rejected(self):
        self.client.post(reverse("products:product_add"),
                         self.product_data(standard_price="-10"))
        self.assertEqual(Product.objects.count(), 0)

    def test_discontinue_keeps_the_product(self):
        self.client.post(reverse("products:product_add"), self.product_data())
        product = Product.objects.get()
        url = reverse("products:product_edit", args=[product.pk])
        self.client.post(url, self.product_data(is_active=""))  # checkbox left empty
        product.refresh_from_db()
        self.assertFalse(product.is_active)
        self.assertTrue(Product.objects.filter(pk=product.pk).exists())

    def test_duplicate_category_under_same_parent_is_rejected(self):
        self.client.post(reverse("products:category_add"), {"name": "lighting", "parent": ""})
        self.assertEqual(Category.objects.count(), 1)

    def test_distributor_cannot_open_product_list(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        self.assertEqual(self.client.get(reverse("products:product_list")).status_code, 403)

    def test_visitor_is_sent_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("products:product_list"))
        self.assertEqual(response.status_code, 302)
