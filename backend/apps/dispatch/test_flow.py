"""End-to-end checks: one order from placement to delivery, and failures in the middle."""

from datetime import date
from decimal import Decimal
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, StockMovement, StockReservation, Warehouse
from apps.inventory.reports import warehouse_totals
from apps.network.models import Customer
from apps.orders.decision_services import approve_order
from apps.orders.draft_services import set_draft_item
from apps.orders.models import OrderStatus as S
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .models import ProofOfDelivery, Shipment
from .picking import start_picking
from .shipping import dispatch_order, update_delivery

PASSWORD = "Test@Pass2026"  # dummy password for tests


class OrderFlowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.manager = User.objects.create_user(
            email="wh@example.com", password=PASSWORD,
            full_name="Warehouse Manager", role=Role.WAREHOUSE_MANAGER, is_active=True,
        )
        dist_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=dist_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin,
            credit_limit=Decimal("5000000.00"),
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        pune = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        nashik = Warehouse.objects.create(code="NSK-02", name="Nashik", city="Nashik", state="MH")
        self.stocks = [
            Stock.objects.create(warehouse=pune, product=self.product, quantity=6),
            Stock.objects.create(warehouse=nashik, product=self.product, quantity=6),
        ]

    def on_hand(self):
        return sum(s.quantity for s in Stock.objects.filter(product=self.product))

    def reserved(self):
        return sum(s.reserved_quantity for s in Stock.objects.filter(product=self.product))

    def approved_and_picking(self, quantity=10):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, quantity)
        self.assertEqual(submit_order(order.pk, self.distributor.user), [])
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        order.refresh_from_db()
        return order

    def test_full_flow_from_placement_to_delivery(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 10)
        self.assertEqual(submit_order(order.pk, self.distributor.user), [])
        approve_order(order.pk, self.admin)
        self.assertEqual((self.on_hand(), self.reserved()), (12, 10))

        start_picking(order.pk, self.manager)
        shipment = dispatch_order(order.pk, "Bluepeak", "TRK-1", self.manager)
        self.assertEqual((self.on_hand(), self.reserved()), (2, 0))

        update_delivery(shipment.pk, "in_transit", self.manager)
        ProofOfDelivery.objects.create(
            shipment=shipment, received_by_name="Amit", stored_name="p.png",
            original_name="p.png", content_type="image/png", size=10, uploaded_by=self.manager,
        )
        update_delivery(shipment.pk, "delivered", self.manager)

        order.refresh_from_db()
        shipment.refresh_from_db()
        self.assertEqual(order.status, S.DELIVERED)
        self.assertEqual(shipment.status, S.DELIVERED)
        self.assertEqual(
            [h.new_status for h in order.history.order_by("changed_at", "pk")],
            [S.DRAFT, S.PLACED, S.PENDING_APPROVAL, S.APPROVED, S.STOCK_ALLOCATED,
             S.PICKING_PACKING, S.DISPATCHED, S.IN_TRANSIT, S.DELIVERED],
        )

    def test_stock_report_matches_the_movements(self):
        order = self.approved_and_picking(10)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        out_total = -sum(m.quantity for m in StockMovement.objects.filter(
            movement_type=StockMovement.Type.OUT))
        report_on_hand = sum(w.on_hand or 0 for w in warehouse_totals())
        self.assertEqual(report_on_hand, 12 - out_total)
        self.assertEqual(out_total, 10)

    def test_failed_dispatch_leaves_stock_unchanged(self):
        order = self.approved_and_picking(10)
        with self.assertRaises(ValidationError):
            dispatch_order(order.pk, "", "", self.manager)  # no transporter
        self.assertEqual((self.on_hand(), self.reserved()), (12, 10))
        self.assertFalse(Shipment.objects.exists())
        order.refresh_from_db()
        self.assertEqual(order.status, S.PICKING_PACKING)

    def test_dispatch_is_rolled_back_when_it_fails_midway(self):
        order = self.approved_and_picking(10)
        with patch("apps.dispatch.shipping.change_order_status", side_effect=RuntimeError("crash")):
            with self.assertRaises(RuntimeError):
                dispatch_order(order.pk, "Bluepeak", "", self.manager)
        # Every stock change made before the crash must be undone
        self.assertEqual((self.on_hand(), self.reserved()), (12, 10))
        self.assertEqual(StockReservation.objects.filter(status="ACTIVE").count(), 2)
        self.assertFalse(Shipment.objects.exists())
        self.assertFalse(StockMovement.objects.filter(
            movement_type=StockMovement.Type.OUT).exists())

    def test_dispatching_twice_removes_stock_only_once(self):
        order = self.approved_and_picking(10)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        with self.assertRaises(ValidationError):
            dispatch_order(order.pk, "Bluepeak", "", self.manager)
        self.assertEqual(self.on_hand(), 2)
        self.assertGreaterEqual(min(s.quantity for s in Stock.objects.all()), 0)

    def test_failed_delivery_can_be_retried_to_success(self):
        order = self.approved_and_picking(10)
        shipment = dispatch_order(order.pk, "Bluepeak", "", self.manager)
        update_delivery(shipment.pk, "in_transit", self.manager)
        update_delivery(shipment.pk, "failed", self.manager, "Nobody at the gate")
        update_delivery(shipment.pk, "retry", self.manager)
        ProofOfDelivery.objects.create(
            shipment=shipment, received_by_name="Amit", stored_name="p.png",
            original_name="p.png", content_type="image/png", size=10, uploaded_by=self.manager,
        )
        update_delivery(shipment.pk, "delivered", self.manager)
        order.refresh_from_db()
        self.assertEqual(order.status, S.DELIVERED)
        self.assertEqual(self.on_hand(), 2)  # the failed attempt did not add or remove stock
