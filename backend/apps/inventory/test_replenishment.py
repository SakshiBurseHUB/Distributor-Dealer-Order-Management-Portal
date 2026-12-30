from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.products.models import Category, Product

from .models import ReplenishmentRequest, Stock, StockMovement, Warehouse
from .replenishment_forms import ReplenishmentForm
from .replenishment_services import (
    approve_replenishment, cancel_replenishment, receive_replenishment,
    request_replenishment, suggested_quantity,
)

PASSWORD = "Test@Pass2026"  # dummy password for tests


class ReplenishmentTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("85.00"),
        )
        self.stock = Stock.objects.create(warehouse=warehouse, product=product,
                                          quantity=2, reorder_level=10)

    def refresh(self):
        self.stock.refresh_from_db()

    def test_suggestion_brings_stock_to_twice_the_reorder_level(self):
        self.assertEqual(suggested_quantity(self.stock), 18)  # 2 x 10 - 2 available

    def test_request_starts_as_requested(self):
        req = request_replenishment(self.stock.pk, 18, self.admin)
        self.assertEqual(req.status, "REQUESTED")

    def test_second_open_request_is_blocked(self):
        request_replenishment(self.stock.pk, 18, self.admin)
        with self.assertRaises(ValidationError):
            request_replenishment(self.stock.pk, 5, self.admin)

    def test_receiving_before_approval_is_blocked(self):
        req = request_replenishment(self.stock.pk, 18, self.admin)
        with self.assertRaises(ValidationError):
            receive_replenishment(req.pk, self.admin)
        self.refresh()
        self.assertEqual(self.stock.quantity, 2)

    def test_approve_then_receive_adds_stock_and_records_movement(self):
        req = request_replenishment(self.stock.pk, 18, self.admin)
        approve_replenishment(req.pk, self.admin)
        receive_replenishment(req.pk, self.admin)
        self.refresh()
        req.refresh_from_db()
        self.assertEqual(self.stock.quantity, 20)
        self.assertEqual(req.status, "RECEIVED")
        movement = StockMovement.objects.get()
        self.assertEqual((movement.movement_type, movement.quantity), ("IN", 18))
        self.assertEqual(movement.reference, f"REPL-{req.pk}")

    def test_received_request_cannot_be_received_again(self):
        req = request_replenishment(self.stock.pk, 5, self.admin)
        approve_replenishment(req.pk, self.admin)
        receive_replenishment(req.pk, self.admin)
        with self.assertRaises(ValidationError):
            receive_replenishment(req.pk, self.admin)
        self.refresh()
        self.assertEqual(self.stock.quantity, 7)

    def test_received_request_cannot_be_cancelled(self):
        req = request_replenishment(self.stock.pk, 5, self.admin)
        approve_replenishment(req.pk, self.admin)
        receive_replenishment(req.pk, self.admin)
        with self.assertRaises(ValidationError):
            cancel_replenishment(req.pk, self.admin)

    def test_requested_request_can_be_cancelled(self):
        req = request_replenishment(self.stock.pk, 5, self.admin)
        cancel_replenishment(req.pk, self.admin)
        req.refresh_from_db()
        self.assertEqual(req.status, "CANCELLED")

    def test_form_rejects_zero(self):
        self.assertFalse(ReplenishmentForm({"quantity": "0"}).is_valid())

    def test_admin_approves_from_list_page(self):
        req = request_replenishment(self.stock.pk, 5, self.admin)
        self.client.force_login(self.admin)
        self.client.post(reverse("inventory:replenishment_action", args=[req.pk]),
                         {"action": "approve"})
        req.refresh_from_db()
        self.assertEqual(req.status, "APPROVED")

    def test_distributor_cannot_open_list(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        self.assertEqual(self.client.get(reverse("inventory:replenishment_list")).status_code, 403)
