from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.products.models import Category, Product

from .movement_forms import StockMovementForm
from .models import Stock, StockMovement, Warehouse
from .services import record_movement

PASSWORD = "Test@Pass2026"  # dummy password for tests


class StockMovementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("85.00"),
        )
        self.stock = Stock.objects.create(warehouse=self.warehouse, product=product, quantity=10)

    def move(self, kind, quantity, user=None):
        return record_movement(self.stock.pk, kind, quantity, user or self.admin)

    def refresh(self):
        self.stock.refresh_from_db()

    def test_stock_in_increases_quantity(self):
        movement = self.move(StockMovement.Type.IN, 5)
        self.refresh()
        self.assertEqual((self.stock.quantity, movement.quantity, movement.balance_after), (15, 5, 15))

    def test_stock_out_decreases_quantity(self):
        movement = self.move(StockMovement.Type.OUT, 4)
        self.refresh()
        self.assertEqual((self.stock.quantity, movement.quantity), (6, -4))

    def test_stock_out_above_stock_is_blocked(self):
        with self.assertRaises(ValidationError):
            self.move(StockMovement.Type.OUT, 11)
        self.refresh()
        self.assertEqual(self.stock.quantity, 10)
        self.assertFalse(StockMovement.objects.exists())

    def test_reserved_stock_cannot_be_sold(self):
        self.stock.reserved_quantity = 5
        self.stock.save()
        with self.assertRaises(ValidationError):
            self.move(StockMovement.Type.OUT, 6)
        self.move(StockMovement.Type.OUT, 5)  # the free 5 can be sold
        self.refresh()
        self.assertEqual(self.stock.quantity, 5)

    def test_negative_adjustment_is_allowed(self):
        movement = self.move(StockMovement.Type.ADJUST, -3)
        self.refresh()
        self.assertEqual((self.stock.quantity, movement.quantity), (7, -3))

    def test_adjustment_cannot_go_below_zero(self):
        with self.assertRaises(ValidationError):
            self.move(StockMovement.Type.ADJUST, -11)

    def test_history_matches_the_stock_balance(self):
        self.move(StockMovement.Type.IN, 5)
        self.move(StockMovement.Type.OUT, 3)
        self.move(StockMovement.Type.ADJUST, -1)
        self.refresh()
        last = self.stock.movements.first()
        self.assertEqual(last.balance_after, self.stock.quantity)
        self.assertEqual(10 + sum(m.quantity for m in self.stock.movements.all()), self.stock.quantity)

    def test_zero_movement_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockMovement.objects.create(stock=self.stock, movement_type="IN", quantity=0,
                                         balance_after=10, created_by=self.admin)

    def test_form_rejects_zero_stock_in(self):
        form = StockMovementForm({"movement_type": "IN", "quantity": "0"})
        self.assertFalse(form.is_valid())

    def test_form_rejects_zero_adjustment(self):
        form = StockMovementForm({"movement_type": "ADJUST", "quantity": "0"})
        self.assertFalse(form.is_valid())

    def test_admin_records_movement_from_page(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("inventory:stock_move", args=[self.stock.pk]),
                         {"movement_type": "IN", "quantity": "3", "reference": "BILL-7"})
        self.refresh()
        self.assertEqual(self.stock.quantity, 13)
        self.assertEqual(self.stock.movements.first().reference, "BILL-7")

    def test_distributor_cannot_record_movement(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        response = self.client.post(reverse("inventory:stock_move", args=[self.stock.pk]),
                                    {"movement_type": "IN", "quantity": "3"})
        self.assertEqual(response.status_code, 403)
        self.refresh()
        self.assertEqual(self.stock.quantity, 10)

    def test_history_page_shows_movements(self):
        self.move(StockMovement.Type.IN, 2)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("inventory:stock_detail", args=[self.stock.pk]))
        self.assertContains(response, "Stock in")
