from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.orders.decision_services import approve_order
from apps.orders.draft_services import set_draft_item
from apps.orders.models import OrderStatus as S
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .models import Shipment
from .picking import start_picking
from .shipping import DEFAULT_DELIVERY_DAYS, dispatch_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


class DelayTests(TestCase):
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
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        Stock.objects.create(warehouse=warehouse, product=product, quantity=50)
        self.product = product

    def dispatched_shipment(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 5)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        return dispatch_order(order.pk, "Bluepeak", "", self.manager)

    def test_dispatch_sets_the_expected_date(self):
        shipment = self.dispatched_shipment()
        self.assertEqual(shipment.expected_date,
                         timezone.localdate() + timedelta(days=DEFAULT_DELIVERY_DAYS))

    def test_not_delayed_on_the_expected_day(self):
        shipment = self.dispatched_shipment()
        shipment.expected_date = timezone.localdate()
        self.assertFalse(shipment.is_delayed)

    def test_delayed_when_past_expected_date_and_not_delivered(self):
        shipment = self.dispatched_shipment()
        shipment.expected_date = timezone.localdate() - timedelta(days=1)
        self.assertTrue(shipment.is_delayed)

    def test_delivered_shipment_is_never_delayed(self):
        shipment = self.dispatched_shipment()
        shipment.expected_date = timezone.localdate() - timedelta(days=3)
        shipment.status = S.DELIVERED
        self.assertFalse(shipment.is_delayed)

    def test_older_shipment_without_date_is_not_delayed(self):
        shipment = self.dispatched_shipment()
        shipment.expected_date = None
        self.assertFalse(shipment.is_delayed)

    def test_list_marks_delayed_shipments(self):
        shipment = self.dispatched_shipment()
        Shipment.objects.filter(pk=shipment.pk).update(
            expected_date=timezone.localdate() - timedelta(days=2))
        self.client.force_login(self.manager)
        response = self.client.get(reverse("dispatch:shipments"))
        self.assertContains(response, "DELAYED")

    def test_delayed_shipments_are_listed_first(self):
        late = self.dispatched_shipment()
        Shipment.objects.filter(pk=late.pk).update(
            expected_date=timezone.localdate() - timedelta(days=2))
        on_time = self.dispatched_shipment()
        Shipment.objects.filter(pk=on_time.pk).update(
            expected_date=timezone.localdate() + timedelta(days=4))
        self.client.force_login(self.manager)
        listed = list(self.client.get(reverse("dispatch:shipments")).context["shipments"])
        self.assertEqual(listed[0].pk, late.pk)
