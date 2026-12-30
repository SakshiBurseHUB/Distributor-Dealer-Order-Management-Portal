from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.inventory.reservation_services import reserve_stock
from apps.network.models import Customer
from apps.products.models import Category, Product

from .decision_services import approve_order, hold_order, reject_order, resume_order
from .draft_services import set_draft_item
from .models import OrderStatus as S
from .services import create_order
from .submit_services import submit_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


class CompanyDecisionTests(TestCase):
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
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        self.pune = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.stock = Stock.objects.create(warehouse=self.pune, product=self.product, quantity=100)

    def pending_order(self, quantity=10):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, quantity)
        self.assertEqual(submit_order(order.pk, self.distributor.user), [])
        order.refresh_from_db()
        return order

    def status_of(self, order):
        order.refresh_from_db()
        return order.status

    def test_approval_reserves_stock_and_allocates(self):
        order = self.pending_order(10)
        approve_order(order.pk, self.admin)
        self.assertEqual(self.status_of(order), S.STOCK_ALLOCATED)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved_quantity, 10)
        self.assertEqual(self.stock.movements.count(), 0)  # reserved, not yet shipped

    def test_reservation_is_split_across_warehouses(self):
        self.stock.quantity = 6
        self.stock.save()
        nashik = Warehouse.objects.create(code="NSK-02", name="Nashik", city="Nashik", state="MH")
        Stock.objects.create(warehouse=nashik, product=self.product, quantity=6)
        order = self.pending_order(10)
        approve_order(order.pk, self.admin)
        reserved = sorted(s.reserved_quantity for s in Stock.objects.filter(product=self.product))
        self.assertEqual(reserved, [4, 6])

    def test_approval_fails_cleanly_when_stock_was_taken(self):
        order = self.pending_order(10)
        reserve_stock(self.stock.pk, 95, "OTHER-1", self.admin)  # another order took 95
        with self.assertRaises(ValidationError):
            approve_order(order.pk, self.admin)
        self.assertEqual(self.status_of(order), S.PENDING_APPROVAL)
        self.stock.refresh_from_db()
        self.assertEqual(self.stock.reserved_quantity, 95)  # nothing extra reserved

    def test_reject_needs_a_reason(self):
        order = self.pending_order()
        with self.assertRaises(ValidationError):
            reject_order(order.pk, self.admin, "   ")
        reject_order(order.pk, self.admin, "Duplicate order")
        self.assertEqual(self.status_of(order), S.REJECTED)

    def test_hold_and_resume(self):
        order = self.pending_order()
        with self.assertRaises(ValidationError):
            hold_order(order.pk, self.admin, "")
        hold_order(order.pk, self.admin, "Please confirm the delivery address")
        self.assertEqual(self.status_of(order), S.ON_HOLD)
        resume_order(order.pk, self.admin)
        self.assertEqual(self.status_of(order), S.PENDING_APPROVAL)

    def test_approved_order_cannot_be_rejected(self):
        order = self.pending_order()
        approve_order(order.pk, self.admin)
        with self.assertRaises(ValidationError):
            reject_order(order.pk, self.admin, "Too late")
        self.assertEqual(self.status_of(order), S.STOCK_ALLOCATED)

    def test_approval_needs_pending_status(self):
        order = create_order(self.distributor, self.admin)
        with self.assertRaises(ValidationError):
            approve_order(order.pk, self.admin)

    def test_distributor_cannot_decide(self):
        order = self.pending_order()
        self.client.force_login(self.distributor.user)
        response = self.client.post(reverse("orders:decision", args=[order.pk]),
                                    {"action": "approve"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.status_of(order), S.PENDING_APPROVAL)

    def test_admin_approves_from_the_page(self):
        order = self.pending_order()
        self.client.force_login(self.admin)
        self.client.post(reverse("orders:decision", args=[order.pk]), {"action": "approve"})
        self.assertEqual(self.status_of(order), S.STOCK_ALLOCATED)

    def test_approve_button_shows_for_admin(self):
        order = self.pending_order()
        self.client.force_login(self.admin)
        response = self.client.get(reverse("orders:detail", args=[order.pk]))
        self.assertContains(response, "Approve and reserve stock")
