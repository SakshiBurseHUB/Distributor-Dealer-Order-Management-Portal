from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, StockMovement, Warehouse
from apps.network.models import Customer
from apps.orders.action_services import cancel_order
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


class ShippingTests(TestCase):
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

    def packed_order(self, quantity=10):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, quantity)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        order.refresh_from_db()
        return order

    def on_hand_total(self):
        return sum(s.quantity for s in Stock.objects.filter(product=self.product))

    def test_dispatch_removes_stock_once_and_records_it(self):
        order = self.packed_order(10)
        dispatch_order(order.pk, "Bluepeak Logistics", "TRK-1", self.manager)
        self.assertEqual(self.on_hand_total(), 2)  # 12 on hand, 10 dispatched
        self.assertEqual(sum(s.reserved_quantity for s in Stock.objects.all()), 0)
        outs = StockMovement.objects.filter(movement_type=StockMovement.Type.OUT)
        self.assertEqual(sum(m.quantity for m in outs), -10)
        self.assertTrue(all(m.reference == order.order_number for m in outs))

    def test_dispatch_creates_shipment_and_moves_order(self):
        order = self.packed_order()
        shipment = dispatch_order(order.pk, "Bluepeak Logistics", "TRK-1", self.manager)
        order.refresh_from_db()
        self.assertEqual(order.status, S.DISPATCHED)
        self.assertTrue(shipment.shipment_number.startswith("SHP-"))
        self.assertEqual(shipment.tracking_number, "TRK-1")

    def test_transporter_is_required(self):
        order = self.packed_order()
        with self.assertRaises(ValidationError):
            dispatch_order(order.pk, "  ", "", self.manager)
        self.assertEqual(self.on_hand_total(), 12)

    def test_dispatch_needs_packing_first(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 5)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        with self.assertRaises(ValidationError):
            dispatch_order(order.pk, "Bluepeak", "", self.manager)

    def test_delivery_steps_end_in_delivered(self):
        order = self.packed_order()
        shipment = dispatch_order(order.pk, "Bluepeak", "", self.manager)
        update_delivery(shipment.pk, "in_transit", self.manager)
        ProofOfDelivery.objects.create(
            shipment=shipment, received_by_name="Test Receiver", stored_name="proof.png",
            original_name="proof.png", content_type="image/png", size=10, uploaded_by=self.manager,
        )
        update_delivery(shipment.pk, "delivered", self.manager)
        order.refresh_from_db()
        shipment.refresh_from_db()
        self.assertEqual((order.status, shipment.status), (S.DELIVERED, S.DELIVERED))
        self.assertIsNotNone(shipment.delivered_at)

    def test_failed_delivery_needs_reason_and_can_be_retried(self):
        order = self.packed_order()
        shipment = dispatch_order(order.pk, "Bluepeak", "", self.manager)
        update_delivery(shipment.pk, "in_transit", self.manager)
        with self.assertRaises(ValidationError):
            update_delivery(shipment.pk, "failed", self.manager, "")
        update_delivery(shipment.pk, "failed", self.manager, "Customer not available")
        update_delivery(shipment.pk, "retry", self.manager)
        order.refresh_from_db()
        self.assertEqual(order.status, S.IN_TRANSIT)

    def test_dispatched_order_cannot_be_cancelled(self):
        order = self.packed_order()
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        with self.assertRaises(ValidationError):
            cancel_order(order.pk, self.admin)

    def test_warehouse_manager_dispatches_from_page(self):
        order = self.packed_order()
        self.client.force_login(self.manager)
        self.client.post(reverse("dispatch:dispatch", args=[order.pk]),
                         {"transporter": "Bluepeak", "tracking_number": "TRK-9"})
        order.refresh_from_db()
        self.assertEqual(order.status, S.DISPATCHED)
        self.assertEqual(Shipment.objects.get().tracking_number, "TRK-9")

    def test_distributor_cannot_dispatch(self):
        order = self.packed_order()
        self.client.force_login(self.distributor.user)
        response = self.client.post(reverse("dispatch:dispatch", args=[order.pk]),
                                    {"transporter": "X"})
        self.assertEqual(response.status_code, 403)
        order.refresh_from_db()
        self.assertEqual(order.status, S.PICKING_PACKING)
