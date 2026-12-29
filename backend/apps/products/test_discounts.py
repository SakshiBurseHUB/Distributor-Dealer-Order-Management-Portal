from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.network.models import Customer

from .discount_forms import QuantityDiscountForm
from .discounts import get_discount_percent, unit_price_for_quantity
from .models import Category, PriceRule, Product, QuantityDiscount

PASSWORD = "Test@Pass2026"  # dummy password for tests


class QuantityDiscountTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("1000.00"),
        )
        self.today = timezone.localdate()

    def discount(self, min_quantity, percent, days_ago=30, valid_to=None):
        return QuantityDiscount.objects.create(
            product=self.product, min_quantity=min_quantity,
            discount_percent=Decimal(percent),
            valid_from=self.today - timedelta(days=days_ago), valid_to=valid_to,
        )

    def test_no_discount_for_small_order(self):
        self.discount(50, "5")
        self.assertEqual(get_discount_percent(self.product, 49), Decimal("0"))

    def test_discount_starts_at_minimum_quantity(self):
        self.discount(50, "5")
        self.assertEqual(get_discount_percent(self.product, 50), Decimal("5"))

    def test_best_discount_wins(self):
        self.discount(10, "2")
        self.discount(50, "5")
        self.assertEqual(get_discount_percent(self.product, 60), Decimal("5"))
        self.assertEqual(get_discount_percent(self.product, 20), Decimal("2"))

    def test_expired_discount_is_ignored(self):
        self.discount(10, "5", days_ago=60, valid_to=self.today - timedelta(days=1))
        self.assertEqual(get_discount_percent(self.product, 20), Decimal("0"))

    def test_future_discount_is_not_used_yet(self):
        QuantityDiscount.objects.create(
            product=self.product, min_quantity=10, discount_percent=Decimal("5"),
            valid_from=self.today + timedelta(days=1),
        )
        self.assertEqual(get_discount_percent(self.product, 20), Decimal("0"))

    def test_final_unit_price_with_discount(self):
        self.discount(50, "5")
        final, base, percent, _ = unit_price_for_quantity(self.product, None, 50)
        self.assertEqual((final, base, percent), (Decimal("950.00"), Decimal("1000.00"), Decimal("5")))

    def test_discount_applies_after_customer_price(self):
        dealer_user = User.objects.create_user(
            email="dealer@example.com", password=PASSWORD,
            full_name="Dealer", role=Role.DEALER, is_active=True,
        )
        dealer = Customer.objects.create(
            user=dealer_user, customer_type=Customer.Type.DEALER,
            parent_distributor=Customer.objects.create(
                user=User.objects.create_user(email="dist@example.com", password=PASSWORD,
                                              full_name="Dist", role=Role.DISTRIBUTOR),
                customer_type=Customer.Type.DISTRIBUTOR, company_name="Dist",
                status=Customer.Status.APPROVED, created_by=self.admin,
            ),
            company_name="Dealer", status=Customer.Status.APPROVED, created_by=self.admin,
        )
        PriceRule.objects.create(product=self.product, customer_type="DEALER",
                                 price=Decimal("850"), valid_from=self.today - timedelta(days=5))
        self.discount(50, "5")
        final, base, _, source = unit_price_for_quantity(self.product, dealer, 50)
        self.assertEqual(base, Decimal("850"))
        self.assertEqual(final, Decimal("807.50"))
        self.assertEqual(source, "Dealer price")

    def test_larger_order_never_pays_more_per_unit(self):
        self.discount(10, "2")
        self.discount(50, "5")
        self.discount(100, "8")
        prices = [unit_price_for_quantity(self.product, None, q)[0] for q in range(1, 130)]
        self.assertEqual(prices, sorted(prices, reverse=True))

    def test_form_rejects_percent_above_100(self):
        form = QuantityDiscountForm({"min_quantity": "10", "discount_percent": "150",
                                     "valid_from": str(self.today)})
        self.assertFalse(form.is_valid())

    def test_form_rejects_zero_minimum_quantity(self):
        form = QuantityDiscountForm({"min_quantity": "0", "discount_percent": "5",
                                     "valid_from": str(self.today)})
        self.assertFalse(form.is_valid())

    def test_form_rejects_end_before_start(self):
        form = QuantityDiscountForm({"min_quantity": "10", "discount_percent": "5",
                                     "valid_from": str(self.today),
                                     "valid_to": str(self.today - timedelta(days=1))})
        self.assertFalse(form.is_valid())

    def test_admin_adds_discount_from_page(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("products:discount_add", args=[self.product.pk]), {
            "min_quantity": "50", "discount_percent": "5", "valid_from": str(self.today),
        })
        self.assertEqual(QuantityDiscount.objects.count(), 1)

    def test_distributor_cannot_add_discount(self):
        distributor = User.objects.create_user(
            email="d@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.client.force_login(distributor)
        response = self.client.post(
            reverse("products:discount_add", args=[self.product.pk]),
            {"min_quantity": "1", "discount_percent": "1", "valid_from": str(self.today)},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(QuantityDiscount.objects.exists())
