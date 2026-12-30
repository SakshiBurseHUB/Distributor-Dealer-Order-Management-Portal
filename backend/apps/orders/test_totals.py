from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.network.models import Customer
from apps.products.models import Category, Product, QuantityDiscount

from .draft_services import remove_draft_item, set_draft_item
from .models import Order, OrderItem
from .services import create_order

PASSWORD = "Test@Pass2026"  # dummy password for tests


class OrderTotalsTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        distributor_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=distributor_user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name="Shree", status=Customer.Status.APPROVED, created_by=self.admin,
        )
        category = Category.objects.create(name="Lighting")
        self.bulb = Product.objects.create(sku="LED-9W", name="LED Bulb 9W", category=category,
                                           standard_price=Decimal("1000.00"), gst_percent=18)
        self.wire = Product.objects.create(sku="WIRE-90", name="Copper Wire", category=category,
                                           standard_price=Decimal("100.00"), gst_percent=5)
        self.order = create_order(self.distributor, self.admin)

    def refresh(self):
        self.order.refresh_from_db()

    def test_single_line_totals(self):
        self.bulb.standard_price = Decimal("850.00")
        self.bulb.save()
        set_draft_item(self.order.pk, self.bulb, 10)
        self.refresh()
        self.assertEqual(
            (self.order.subtotal, self.order.discount_total, self.order.gst_total, self.order.grand_total),
            (Decimal("8500.00"), Decimal("0.00"), Decimal("1530.00"), Decimal("10030.00")),
        )

    def test_quantity_discount_is_taken_off_before_gst(self):
        QuantityDiscount.objects.create(product=self.bulb, min_quantity=50,
                                        discount_percent=Decimal("5"),
                                        valid_from=timezone.localdate() - timedelta(days=1))
        set_draft_item(self.order.pk, self.bulb, 50)
        self.refresh()
        self.assertEqual(
            (self.order.subtotal, self.order.discount_total, self.order.gst_total, self.order.grand_total),
            (Decimal("50000.00"), Decimal("2500.00"), Decimal("8550.00"), Decimal("56050.00")),
        )

    def test_two_products_with_different_gst_rates(self):
        set_draft_item(self.order.pk, self.bulb, 1)
        set_draft_item(self.order.pk, self.wire, 5)
        self.refresh()
        self.assertEqual(self.order.subtotal, Decimal("1500.00"))
        self.assertEqual(self.order.gst_total, Decimal("205.00"))  # 180 + 25
        self.assertEqual(self.order.grand_total, Decimal("1705.00"))

    def test_money_is_rounded_to_paise(self):
        self.wire.standard_price = Decimal("33.33")
        self.wire.save()
        set_draft_item(self.order.pk, self.wire, 3)
        self.refresh()
        self.assertEqual((self.order.subtotal, self.order.gst_total, self.order.grand_total),
                         (Decimal("99.99"), Decimal("5.00"), Decimal("104.99")))

    def test_quantity_change_updates_totals(self):
        set_draft_item(self.order.pk, self.bulb, 1)
        set_draft_item(self.order.pk, self.bulb, 2)
        self.refresh()
        self.assertEqual(self.order.subtotal, Decimal("2000.00"))

    def test_removing_an_item_updates_totals(self):
        set_draft_item(self.order.pk, self.bulb, 1)
        item = OrderItem.objects.get()
        remove_draft_item(item.pk)
        self.refresh()
        self.assertEqual(self.order.grand_total, Decimal("0.00"))

    def test_empty_draft_has_zero_totals(self):
        self.refresh()
        self.assertEqual(self.order.grand_total, Decimal("0.00"))

    def test_order_page_shows_grand_total(self):
        set_draft_item(self.order.pk, self.bulb, 1)
        self.client.force_login(self.distributor.user)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertContains(response, "1180.00")
