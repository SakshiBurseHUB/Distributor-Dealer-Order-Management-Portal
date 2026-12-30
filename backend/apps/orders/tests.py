from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.accounts.models import Role, User
from apps.network.models import Customer

from .models import Order, OrderItem, OrderStatus, OrderStatusHistory
from .rules import can_move
from .services import change_order_status, create_order

PASSWORD = "Test@Pass2026"  # dummy password for tests
S = OrderStatus


class OrderTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        dealer_user = User.objects.create_user(
            email="dealer@example.com", password=PASSWORD,
            full_name="Dealer", role=Role.DEALER, is_active=True,
        )
        distributor = Customer.objects.create(
            user=User.objects.create_user(email="dist@example.com", password=PASSWORD,
                                          full_name="Dist", role=Role.DISTRIBUTOR, is_active=True),
            customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin,
        )
        self.dealer = Customer.objects.create(
            user=dealer_user, customer_type=Customer.Type.DEALER, parent_distributor=distributor,
            company_name="Om Traders", status=Customer.Status.APPROVED, created_by=self.admin,
        )

    def test_new_order_is_draft_with_number_and_history(self):
        order = create_order(self.dealer, self.admin)
        self.assertEqual(order.status, S.DRAFT)
        self.assertTrue(order.order_number.startswith("ORD-"))
        self.assertEqual(OrderStatusHistory.objects.filter(order=order).count(), 1)

    def test_order_numbers_are_unique(self):
        first = create_order(self.dealer, self.admin)
        second = create_order(self.dealer, self.admin)
        self.assertNotEqual(first.order_number, second.order_number)

    def test_allowed_move_is_saved_and_recorded(self):
        order = create_order(self.dealer, self.admin)
        change_order_status(order.pk, S.PLACED, self.dealer.user, "Submitted by dealer")
        order.refresh_from_db()
        self.assertEqual(order.status, S.PLACED)
        last = order.history.last()
        self.assertEqual((last.old_status, last.new_status), (S.DRAFT, S.PLACED))

    def test_skipping_a_step_is_blocked(self):
        order = create_order(self.dealer, self.admin)
        with self.assertRaises(ValidationError):
            change_order_status(order.pk, S.APPROVED, self.admin)
        order.refresh_from_db()
        self.assertEqual(order.status, S.DRAFT)

    def test_dealer_cannot_cancel_after_approval(self):
        order = create_order(self.dealer, self.admin)
        for step in (S.PLACED, S.PENDING_APPROVAL, S.APPROVED):
            change_order_status(order.pk, step, self.admin)
        with self.assertRaises(ValidationError):
            change_order_status(order.pk, S.CANCELLED, self.dealer.user)

    def test_rejected_order_is_final(self):
        self.assertFalse(can_move(S.REJECTED, S.APPROVED))
        self.assertFalse(can_move(S.COMPLETED, S.DRAFT))

    def test_delivery_failed_can_be_retried(self):
        self.assertTrue(can_move(S.DELIVERY_FAILED, S.IN_TRANSIT))

    def test_full_happy_path_to_completed(self):
        order = create_order(self.dealer, self.admin)
        path = [S.PLACED, S.PENDING_APPROVAL, S.APPROVED, S.STOCK_ALLOCATED,
                S.PICKING_PACKING, S.DISPATCHED, S.IN_TRANSIT, S.DELIVERED, S.COMPLETED]
        for step in path:
            change_order_status(order.pk, step, self.admin)
        order.refresh_from_db()
        self.assertEqual(order.status, S.COMPLETED)
        self.assertEqual(order.history.count(), len(path) + 1)

    def test_totals_start_at_zero(self):
        order = create_order(self.dealer, self.admin)
        self.assertEqual(order.grand_total, Decimal("0.00"))

    def test_item_quantity_zero_is_rejected_by_database(self):
        from apps.products.models import Category, Product
        order = create_order(self.dealer, self.admin)
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("85.00"),
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            OrderItem.objects.create(order=order, product=product, quantity=0,
                                     unit_price=Decimal("85"), gst_percent=18,
                                     line_total=Decimal("0"))
