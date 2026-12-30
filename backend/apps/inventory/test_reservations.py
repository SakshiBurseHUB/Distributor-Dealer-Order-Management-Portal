from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.products.models import Category, Product

from .models import Stock, StockMovement, StockReservation, Warehouse
from .reservation_forms import ReservationForm
from .reservation_services import dispatch_reservation, release_reservation, reserve_stock

PASSWORD = "Test@Pass2026"  # dummy password for tests


class ReservationTests(TestCase):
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
        self.stock = Stock.objects.create(warehouse=warehouse, product=product, quantity=10)

    def refresh(self):
        self.stock.refresh_from_db()

    def test_reserve_holds_units(self):
        reserve_stock(self.stock.pk, 4, "ORD-1", self.admin)
        self.refresh()
        self.assertEqual((self.stock.reserved_quantity, self.stock.available_quantity), (4, 6))

    def test_cannot_reserve_more_than_free_stock(self):
        reserve_stock(self.stock.pk, 6, "ORD-1", self.admin)
        with self.assertRaises(ValidationError):
            reserve_stock(self.stock.pk, 5, "ORD-2", self.admin)
        self.refresh()
        self.assertEqual(self.stock.reserved_quantity, 6)

    def test_release_frees_units(self):
        reservation = reserve_stock(self.stock.pk, 4, "ORD-1", self.admin)
        release_reservation(reservation.pk, self.admin)
        self.refresh()
        reservation.refresh_from_db()
        self.assertEqual((self.stock.reserved_quantity, reservation.status), (0, "RELEASED"))

    def test_released_reservation_cannot_be_released_again(self):
        reservation = reserve_stock(self.stock.pk, 4, "ORD-1", self.admin)
        release_reservation(reservation.pk, self.admin)
        with self.assertRaises(ValidationError):
            release_reservation(reservation.pk, self.admin)

    def test_dispatch_removes_stock_and_records_movement(self):
        reservation = reserve_stock(self.stock.pk, 4, "ORD-1", self.admin)
        dispatch_reservation(reservation.pk, self.admin)
        self.refresh()
        reservation.refresh_from_db()
        self.assertEqual((self.stock.quantity, self.stock.reserved_quantity), (6, 0))
        self.assertEqual(reservation.status, "CONSUMED")
        movement = StockMovement.objects.get()
        self.assertEqual((movement.quantity, movement.reference), (-4, "ORD-1"))

    def test_dispatched_reservation_cannot_be_released(self):
        reservation = reserve_stock(self.stock.pk, 4, "ORD-1", self.admin)
        dispatch_reservation(reservation.pk, self.admin)
        with self.assertRaises(ValidationError):
            release_reservation(reservation.pk, self.admin)

    def test_reserved_units_cannot_be_sold_by_stock_out(self):
        from .services import record_movement
        reserve_stock(self.stock.pk, 8, "ORD-1", self.admin)
        with self.assertRaises(ValidationError):
            record_movement(self.stock.pk, StockMovement.Type.OUT, 5, self.admin)

    def test_zero_reservation_is_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            StockReservation.objects.create(stock=self.stock, quantity=0, created_by=self.admin)

    def test_form_rejects_zero(self):
        self.assertFalse(ReservationForm({"quantity": "0"}).is_valid())

    def test_admin_reserves_from_page(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("inventory:stock_reserve", args=[self.stock.pk]),
                         {"quantity": "3", "reference": "ORD-9"})
        self.refresh()
        self.assertEqual(self.stock.reserved_quantity, 3)

    def test_distributor_cannot_reserve(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        response = self.client.post(reverse("inventory:stock_reserve", args=[self.stock.pk]),
                                    {"quantity": "3"})
        self.assertEqual(response.status_code, 403)
        self.refresh()
        self.assertEqual(self.stock.reserved_quantity, 0)
