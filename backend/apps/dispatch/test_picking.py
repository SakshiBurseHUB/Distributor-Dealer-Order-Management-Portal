from decimal import Decimal

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.orders.draft_services import set_draft_item
from apps.orders.decision_services import approve_order
from apps.orders.models import OrderStatus as S
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .picking import picking_lines, start_picking

PASSWORD = "Test@Pass2026"  # dummy password for tests


class PickingTests(TestCase):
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
        self.pune = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.nashik = Warehouse.objects.create(code="NSK-02", name="Nashik", city="Nashik", state="MH")
        Stock.objects.create(warehouse=self.pune, product=self.product, quantity=6)
        Stock.objects.create(warehouse=self.nashik, product=self.product, quantity=6)

    def allocated_order(self, quantity=10):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, quantity)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        order.refresh_from_db()
        return order

    def test_picking_list_is_split_by_warehouse(self):
        order = self.allocated_order(10)
        groups = picking_lines(order)
        totals = {g["warehouse"].code: g["lines"][0]["quantity"] for g in groups}
        self.assertEqual(totals, {"NSK-02": 4, "PUNE-01": 6})

    def test_start_picking_moves_to_picking_and_packing(self):
        order = self.allocated_order()
        start_picking(order.pk, self.manager)
        order.refresh_from_db()
        self.assertEqual(order.status, S.PICKING_PACKING)

    def test_picking_cannot_start_twice(self):
        order = self.allocated_order()
        start_picking(order.pk, self.manager)
        with self.assertRaises(ValidationError):
            start_picking(order.pk, self.manager)

    def test_warehouse_manager_sees_packing_list(self):
        order = self.allocated_order()
        self.client.force_login(self.manager)
        response = self.client.get(reverse("dispatch:packing_list", args=[order.pk]))
        self.assertContains(response, "LED Bulb 9W")
        self.assertContains(response, "PUNE-01")

    def test_warehouse_manager_starts_picking_from_page(self):
        order = self.allocated_order()
        self.client.force_login(self.manager)
        self.client.post(reverse("dispatch:start_picking", args=[order.pk]))
        order.refresh_from_db()
        self.assertEqual(order.status, S.PICKING_PACKING)

    def test_distributor_cannot_open_picking(self):
        order = self.allocated_order()
        self.client.force_login(self.distributor.user)
        self.assertEqual(self.client.get(reverse("dispatch:packing_list", args=[order.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("dispatch:picking_list")).status_code, 403)

    def test_pending_order_is_not_in_picking(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 10)
        submit_order(order.pk, self.distributor.user)
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(reverse("dispatch:packing_list", args=[order.pk])).status_code, 404)
