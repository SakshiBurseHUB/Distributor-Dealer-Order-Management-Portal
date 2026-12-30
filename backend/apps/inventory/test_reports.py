from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.products.models import Category, Product

from .models import Stock, Warehouse
from .reports import low_stock_items, warehouse_totals

PASSWORD = "Test@Pass2026"  # dummy password for tests


class StockReportTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(self.admin)
        self.pune = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.nashik = Warehouse.objects.create(code="NSK-02", name="Nashik", city="Nashik", state="MH")
        category = Category.objects.create(name="Lighting")
        self.led = Product.objects.create(sku="LED-9W", name="LED Bulb 9W", category=category,
                                          standard_price=Decimal("85.00"))
        self.fan = Product.objects.create(sku="FAN-1200", name="Ceiling Fan", category=category,
                                          standard_price=Decimal("1450.00"))

    def stock(self, warehouse, product, quantity, reorder_level, reserved=0):
        return Stock.objects.create(warehouse=warehouse, product=product, quantity=quantity,
                                    reserved_quantity=reserved, reorder_level=reorder_level)

    def test_stock_at_reorder_level_raises_alert(self):
        row = self.stock(self.pune, self.led, 10, 10)
        self.assertIn(row, low_stock_items())

    def test_stock_above_reorder_level_is_fine(self):
        row = self.stock(self.pune, self.led, 10, 5)
        self.assertNotIn(row, low_stock_items())

    def test_zero_reorder_level_means_no_alert(self):
        row = self.stock(self.pune, self.led, 0, 0)
        self.assertNotIn(row, low_stock_items())

    def test_reserved_stock_is_not_counted_as_free(self):
        row = self.stock(self.pune, self.led, 10, 5, reserved=7)  # free = 3, below 5
        self.assertIn(row, low_stock_items())

    def test_totals_show_value_at_standard_price(self):
        self.stock(self.pune, self.led, 10, 0)  # 10 x 85.00
        pune = warehouse_totals().get(code="PUNE-01")
        self.assertEqual(pune.value, Decimal("850.00"))
        self.assertEqual(pune.on_hand, 10)

    def test_report_page_shows_low_stock_product(self):
        self.stock(self.pune, self.led, 2, 10)
        response = self.client.get(reverse("inventory:stock_report"))
        self.assertContains(response, "LED Bulb 9W")

    def test_report_can_filter_by_warehouse(self):
        self.stock(self.pune, self.led, 2, 10)
        self.stock(self.nashik, self.fan, 1, 5)
        response = self.client.get(reverse("inventory:stock_report"), {"warehouse": self.nashik.pk})
        self.assertContains(response, "Ceiling Fan")
        self.assertNotContains(response, "LED Bulb 9W")

    def test_admin_sets_reorder_level(self):
        row = self.stock(self.pune, self.led, 10, 0)
        self.client.post(reverse("inventory:stock_reorder", args=[row.pk]), {"reorder_level": "8"})
        row.refresh_from_db()
        self.assertEqual(row.reorder_level, 8)

    def test_negative_reorder_level_is_rejected(self):
        row = self.stock(self.pune, self.led, 10, 3)
        self.client.post(reverse("inventory:stock_reorder", args=[row.pk]), {"reorder_level": "-4"})
        row.refresh_from_db()
        self.assertEqual(row.reorder_level, 3)

    def test_distributor_cannot_open_report(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        self.assertEqual(self.client.get(reverse("inventory:stock_report")).status_code, 403)
