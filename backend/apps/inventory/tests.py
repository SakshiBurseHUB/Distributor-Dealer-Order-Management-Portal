from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.products.models import Category, Product

from .forms import StockRowForm
from .models import Stock, Warehouse

PASSWORD = "Test@Pass2026"  # dummy password for tests


class WarehouseTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(self.admin)
        self.warehouse = Warehouse.objects.create(
            code="pune-01", name="Pune Main", city="Pune", state="Maharashtra",
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("85.00"),
        )

    def test_code_is_saved_in_capitals(self):
        self.assertEqual(self.warehouse.code, "PUNE-01")

    def test_duplicate_code_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Warehouse.objects.create(code="PUNE-01", name="Copy", city="Pune", state="MH")

    def test_admin_adds_product_to_warehouse(self):
        self.client.post(reverse("inventory:stock_add", args=[self.warehouse.pk]),
                         {"product": self.product.pk, "reorder_level": "10"})
        stock = Stock.objects.get()
        self.assertEqual((stock.quantity, stock.reorder_level), (0, 10))

    def test_same_product_cannot_be_added_twice(self):
        Stock.objects.create(warehouse=self.warehouse, product=self.product)
        form = StockRowForm({"product": self.product.pk, "reorder_level": "5"},
                            warehouse=self.warehouse)
        self.assertFalse(form.is_valid())

    def test_reserved_cannot_exceed_quantity(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Stock.objects.create(warehouse=self.warehouse, product=self.product,
                                 quantity=5, reserved_quantity=6)

    def test_available_quantity(self):
        stock = Stock.objects.create(warehouse=self.warehouse, product=self.product,
                                     quantity=20, reserved_quantity=5)
        self.assertEqual(stock.available_quantity, 15)

    def test_detail_page_shows_stock(self):
        Stock.objects.create(warehouse=self.warehouse, product=self.product, quantity=3)
        response = self.client.get(reverse("inventory:warehouse_detail", args=[self.warehouse.pk]))
        self.assertContains(response, "LED Bulb 9W")

    def test_distributor_cannot_open_warehouses(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        response = self.client.get(reverse("inventory:warehouse_list"))
        self.assertEqual(response.status_code, 403)
