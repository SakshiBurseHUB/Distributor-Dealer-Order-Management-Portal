from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.products.models import Category, Product

from .action_services import cancel_order, withdraw_order
from .draft_services import set_draft_item
from .models import OrderStatus as S
from .services import change_order_status, create_order
from .submit_services import submit_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


class OrderActionTests(TestCase):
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
        other_user = User.objects.create_user(
            email="other@example.com", password=PASSWORD,
            full_name="Other", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.other = Customer.objects.create(
            user=other_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Other",
            status=Customer.Status.APPROVED, created_by=self.admin,
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        self.warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        self.stock = Stock.objects.create(warehouse=self.warehouse, product=self.product, quantity=100)

    def new_draft(self):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, 10)
        return order

    def new_pending(self):
        order = self.new_draft()
        self.assertEqual(submit_order(order.pk, self.distributor.user), [])
        order.refresh_from_db()
        return order

    def new_approved(self):
        order = self.new_pending()
        change_order_status(order.pk, S.APPROVED, self.admin, "Approved")
        order.refresh_from_db()
        return order

    def status_of(self, order):
        order.refresh_from_db()
        return order.status

    def test_buyer_cancels_a_draft(self):
        order = self.new_draft()
        cancel_order(order.pk, self.distributor.user)
        self.assertEqual(self.status_of(order), S.CANCELLED)

    def test_buyer_cancels_before_approval(self):
        order = self.new_pending()
        cancel_order(order.pk, self.distributor.user, "Customer changed mind")
        self.assertEqual(self.status_of(order), S.CANCELLED)

    def test_nobody_can_cancel_after_approval(self):
        order = self.new_approved()
        with self.assertRaises(ValidationError):
            cancel_order(order.pk, self.admin)
        self.assertEqual(self.status_of(order), S.APPROVED)

    def test_cancel_uses_no_stock(self):
        order = self.new_pending()
        cancel_order(order.pk, self.distributor.user)
        self.stock.refresh_from_db()
        self.assertEqual((self.stock.quantity, self.stock.reserved_quantity), (100, 0))

    def test_withdraw_returns_order_to_draft_and_allows_edits(self):
        order = self.new_pending()
        withdraw_order(order.pk, self.distributor.user)
        self.assertEqual(self.status_of(order), S.DRAFT)
        set_draft_item(order.pk, self.product, 12)  # editing works again
        self.assertEqual(order.items.get().quantity, 12)

    def test_only_pending_orders_can_be_withdrawn(self):
        order = self.new_approved()
        with self.assertRaises(ValidationError):
            withdraw_order(order.pk, self.distributor.user)
        self.assertEqual(self.status_of(order), S.APPROVED)

    def test_other_customer_cannot_cancel(self):
        order = self.new_pending()
        self.client.force_login(self.other.user)
        response = self.client.post(reverse("orders:cancel", args=[order.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.status_of(order), S.PENDING_APPROVAL)

    def test_admin_can_cancel_before_approval(self):
        order = self.new_pending()
        self.client.force_login(self.admin)
        self.client.post(reverse("orders:cancel", args=[order.pk]), {"reason": "Duplicate"})
        self.assertEqual(self.status_of(order), S.CANCELLED)

    def test_admin_cannot_cancel_after_approval(self):
        order = self.new_approved()
        self.client.force_login(self.admin)
        self.client.post(reverse("orders:cancel", args=[order.pk]))
        self.assertEqual(self.status_of(order), S.APPROVED)

    def test_admin_cannot_withdraw_for_a_customer(self):
        order = self.new_pending()
        self.client.force_login(self.admin)
        response = self.client.post(reverse("orders:withdraw", args=[order.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.status_of(order), S.PENDING_APPROVAL)

    def test_cancelled_order_cannot_be_withdrawn(self):
        order = self.new_pending()
        cancel_order(order.pk, self.distributor.user)
        with self.assertRaises(ValidationError):
            withdraw_order(order.pk, self.distributor.user)

    def test_cancel_button_shows_before_approval(self):
        order = self.new_pending()
        self.client.force_login(self.distributor.user)
        response = self.client.get(reverse("orders:detail", args=[order.pk]))
        self.assertContains(response, "Cancel order")
        self.assertContains(response, "Withdraw to edit")

    def test_cancel_button_hidden_after_approval(self):
        order = self.new_approved()
        self.client.force_login(self.distributor.user)
        response = self.client.get(reverse("orders:detail", args=[order.pk]))
        self.assertNotContains(response, "Cancel order")
