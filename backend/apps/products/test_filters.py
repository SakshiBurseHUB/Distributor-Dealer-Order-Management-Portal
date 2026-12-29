from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import Category, Product

PASSWORD = "Test@Pass2026"  # dummy password for tests


class ProductFilterTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(admin)
        self.lighting = Category.objects.create(name="Lighting")
        self.wires = Category.objects.create(name="Wires")
        self.led = self.make(sku="LED-9W", name="LED Bulb 9W", category=self.lighting,
                             price="85.00", gst=18, unit="PCS")
        self.wire = self.make(sku="WIRE-90", name="Copper Wire", category=self.wires,
                              price="1980.00", gst=18, unit="MTR")
        self.old = self.make(sku="OLD-1", name="Old Lamp", category=self.lighting,
                             price="40.00", gst=5, unit="PCS", active=False)
        self.url = reverse("products:product_list")

    def make(self, sku, name, category, price, gst, unit, active=True):
        return Product.objects.create(
            sku=sku, name=name, category=category, standard_price=Decimal(price),
            gst_percent=gst, unit=unit, is_active=active,
        )

    def skus(self, params=""):
        response = self.client.get(f"{self.url}?{params}")
        self.assertEqual(response.status_code, 200)
        return [p.sku for p in response.context["products"]]

    def test_no_filter_shows_everything(self):
        self.assertCountEqual(self.skus(), ["LED-9W", "WIRE-90", "OLD-1"])

    def test_search_by_name(self):
        self.assertEqual(self.skus("q=bulb"), ["LED-9W"])

    def test_search_ignores_capital_letters(self):
        self.assertEqual(self.skus("q=wire-90"), ["WIRE-90"])

    def test_filter_by_category(self):
        self.assertEqual(self.skus(f"category={self.wires.pk}"), ["WIRE-90"])

    def test_filter_discontinued(self):
        self.assertEqual(self.skus("status=discontinued"), ["OLD-1"])

    def test_filter_by_gst_rate(self):
        self.assertEqual(self.skus("gst_percent=5"), ["OLD-1"])

    def test_price_range(self):
        self.assertCountEqual(self.skus("min_price=50&max_price=2000"), ["LED-9W", "WIRE-90"])

    def test_sort_by_price_high_to_low(self):
        self.assertEqual(self.skus("sort=-standard_price")[0], "WIRE-90")

    def test_minimum_above_maximum_shows_error(self):
        response = self.client.get(f"{self.url}?min_price=500&max_price=100")
        self.assertContains(response, "Minimum price cannot be more than maximum price.")
        self.assertEqual(len(response.context["products"]), 3)

    def test_pagination_keeps_filters(self):
        response = self.client.get(f"{self.url}?q=lamp&status=&page=1")
        self.assertEqual(response.context["filter_query"], "q=lamp&status=")

    def test_distributor_cannot_open_list(self):
        self.client.force_login(User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        ))
        self.assertEqual(self.client.get(self.url).status_code, 403)
