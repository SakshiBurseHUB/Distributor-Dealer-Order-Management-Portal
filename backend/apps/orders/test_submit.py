from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.products.models import Category, Product

from .draft_services import set_draft_item
from .models import Order, OrderStatus
from .services import create_order
from .submit_services import submit_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


class PlaceOrderTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        dist_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=dist_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin,
            credit_limit=Decimal("500000.00"),
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18, minimum_order_quantity=1,
        )
        self.warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.stock = Stock.objects.create(warehouse=self.warehouse, product=self.product, quantity=100)
        self.order = create_order(self.distributor, self.admin)

    def draft(self, quantity):
        set_draft_item(self.order.pk, self.product, quantity)

    def place(self):
        return submit_order(self.order.pk, self.distributor.user)

    def refresh(self):
        self.order.refresh_from_db()

    def test_valid_order_is_placed(self):
        self.draft(10)
        self.assertEqual(self.place(), [])
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.PENDING_APPROVAL)
        self.assertEqual(self.order.history.count(), 3)  # created, placed, pending approval

    def test_not_enough_stock_keeps_order_as_draft(self):
        self.stock.quantity = 5
        self.stock.save()
        self.draft(5)
        self.stock.quantity = 3
        self.stock.save()
        problems = self.place()
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
        self.assertTrue(any("only 3 units are free" in p for p in problems))

    def test_reserved_stock_is_not_free(self):
        self.stock.reserved_quantity = 95
        self.stock.save()
        self.draft(10)
        self.assertTrue(self.place())
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)

    def test_stock_in_two_warehouses_is_added_together(self):
        second = Warehouse.objects.create(code="NSK-02", name="Nashik", city="Nashik", state="MH")
        self.stock.quantity = 6
        self.stock.save()
        Stock.objects.create(warehouse=second, product=self.product, quantity=6)
        self.draft(10)
        self.assertEqual(self.place(), [])

    def test_credit_limit_blocks_large_order(self):
        self.distributor.credit_limit = Decimal("1000.00")
        self.distributor.save()
        self.draft(10)  # total is about 10,030
        problems = self.place()
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
        self.assertTrue(any("available credit" in p for p in problems))

    def test_changed_price_is_saved_and_order_is_not_placed(self):
        self.draft(10)
        self.product.standard_price = Decimal("900.00")
        self.product.save()
        problems = self.place()
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
        self.assertEqual(self.order.items.get().unit_price, Decimal("900.00"))
        self.assertTrue(any("price has changed" in p for p in problems))

    def test_discontinued_product_blocks_the_order(self):
        self.draft(10)
        self.product.is_active = False
        self.product.save()
        self.assertTrue(self.place())
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)

    def test_minimum_order_raised_after_drafting_blocks_the_order(self):
        self.draft(10)
        self.product.minimum_order_quantity = 20
        self.product.save()
        problems = self.place()
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
        self.assertTrue(any("minimum" in p.lower() for p in problems))

    def test_empty_order_cannot_be_placed(self):
        self.assertEqual(self.place(), ["Add at least one product before placing the order."])

    def test_placed_order_cannot_be_placed_again(self):
        self.draft(10)
        self.place()
        with self.assertRaises(ValidationError):
            self.place()

    def test_customer_places_order_from_page(self):
        self.draft(10)
        self.client.force_login(self.distributor.user)
        self.client.post(reverse("orders:submit", args=[self.order.pk]))
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.PENDING_APPROVAL)

    def test_other_customer_cannot_place_it(self):
        self.draft(10)
        other_user = User.objects.create_user(
            email="other@example.com", password=PASSWORD,
            full_name="Other", role=Role.DISTRIBUTOR, is_active=True,
        )
        Customer.objects.create(user=other_user, customer_type=Customer.Type.DISTRIBUTOR,
                                company_name="Other", status=Customer.Status.APPROVED,
                                created_by=self.admin)
        self.client.force_login(other_user)
        response = self.client.post(reverse("orders:submit", args=[self.order.pk]))
        self.assertEqual(response.status_code, 404)
        self.refresh()
        self.assertEqual(self.order.status, OrderStatus.DRAFT)
