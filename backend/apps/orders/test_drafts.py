from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.network.models import Customer
from apps.products.models import Category, PriceRule, Product

from .draft_services import set_draft_item
from .models import Order, OrderItem, OrderStatus

PASSWORD = "Test@Pass2026"  # dummy password for tests


class DraftOrderTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.distributor = self.make_customer("dist@example.com", Customer.Type.DISTRIBUTOR)
        self.dealer = self.make_customer("dealer@example.com", Customer.Type.DEALER,
                                         parent=self.distributor)
        self.other_dealer = self.make_customer("other@example.com", Customer.Type.DEALER,
                                               parent=self.distributor)
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("1000.00"), minimum_order_quantity=5,
        )
        PriceRule.objects.create(product=self.product, customer_type="DEALER",
                                 price=Decimal("850.00"),
                                 valid_from=timezone.localdate() - timedelta(days=1))

    def make_customer(self, email, customer_type, parent=None, status=Customer.Status.APPROVED):
        role = Role.DISTRIBUTOR if customer_type == Customer.Type.DISTRIBUTOR else Role.DEALER
        user = User.objects.create_user(email=email, password=PASSWORD, full_name=email,
                                        role=role, is_active=True)
        return Customer.objects.create(
            user=user, customer_type=customer_type, parent_distributor=parent,
            company_name=email, status=status, created_by=self.admin,
        )

    def start_draft(self, user):
        self.client.force_login(user)
        self.client.post(reverse("orders:new"))
        return Order.objects.filter(customer=user.customer).latest("pk")

    def add(self, order, product, quantity):
        self.client.post(reverse("orders:add_item", args=[order.pk]),
                         {"product": product.pk, "quantity": str(quantity)})

    def test_dealer_starts_a_draft(self):
        order = self.start_draft(self.dealer.user)
        self.assertEqual(order.status, OrderStatus.DRAFT)

    def test_distributor_can_start_a_draft(self):
        order = self.start_draft(self.distributor.user)
        self.assertEqual(order.customer, self.distributor)

    def test_admin_cannot_start_a_draft(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("orders:new")).status_code, 403)

    def test_pending_account_cannot_start_a_draft(self):
        pending = self.make_customer("new@example.com", Customer.Type.DEALER,
                                     parent=self.distributor, status=Customer.Status.PENDING)
        self.client.force_login(pending.user)
        self.client.post(reverse("orders:new"))
        self.assertFalse(Order.objects.filter(customer=pending).exists())

    def test_item_is_saved_with_the_dealer_price(self):
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 10)
        item = OrderItem.objects.get()
        self.assertEqual((item.unit_price, item.line_total), (Decimal("850.00"), Decimal("8500.00")))

    def test_below_minimum_order_quantity_is_blocked(self):
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 3)
        self.assertFalse(OrderItem.objects.exists())

    def test_discontinued_product_cannot_be_added(self):
        self.product.is_active = False
        self.product.save()
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 10)
        self.assertFalse(OrderItem.objects.exists())

    def test_quantity_can_be_changed(self):
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 10)
        item = OrderItem.objects.get()
        self.client.post(reverse("orders:update_item", args=[item.pk]), {"quantity": "12"})
        item.refresh_from_db()
        self.assertEqual(item.quantity, 12)

    def test_item_can_be_removed(self):
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 10)
        item = OrderItem.objects.get()
        self.client.post(reverse("orders:remove_item", args=[item.pk]))
        self.assertFalse(OrderItem.objects.exists())

    def test_saved_price_does_not_change_when_the_rule_changes(self):
        order = self.start_draft(self.dealer.user)
        self.add(order, self.product, 10)
        PriceRule.objects.update(price=Decimal("800.00"))
        item = OrderItem.objects.get()
        self.assertEqual(item.unit_price, Decimal("850.00"))

    def test_placed_order_cannot_be_changed(self):
        order = self.start_draft(self.dealer.user)
        order.status = OrderStatus.PLACED
        order.save()
        self.add(order, self.product, 10)
        self.assertFalse(OrderItem.objects.exists())

    def test_other_dealer_cannot_see_the_order(self):
        order = self.start_draft(self.dealer.user)
        self.client.force_login(self.other_dealer.user)
        url = reverse("orders:detail", args=[order.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_other_dealer_cannot_change_the_order(self):
        order = self.start_draft(self.dealer.user)
        self.client.force_login(self.other_dealer.user)
        response = self.client.post(reverse("orders:add_item", args=[order.pk]),
                                    {"product": self.product.pk, "quantity": "10"})
        self.assertEqual(response.status_code, 404)
        self.assertFalse(OrderItem.objects.exists())

    def test_admin_can_view_but_not_add_items(self):
        order = self.start_draft(self.dealer.user)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("orders:detail", args=[order.pk])).status_code, 200)
        self.add(order, self.product, 10)
        self.assertFalse(OrderItem.objects.exists())

    def test_set_draft_item_service_rejects_placed_order(self):
        order = self.start_draft(self.dealer.user)
        order.status = OrderStatus.PLACED
        order.save()
        from django.core.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            set_draft_item(order.pk, self.product, 10)
