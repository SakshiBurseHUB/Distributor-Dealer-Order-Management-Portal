from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.network.models import Customer

from .models import Category, PriceRule, Product
from .price_forms import PriceRuleForm
from .pricing import get_price

PASSWORD = "Test@Pass2026"  # dummy password for tests


class PricingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("1000.00"),
        )
        self.distributor = self.make_customer("dist@example.com", Customer.Type.DISTRIBUTOR)
        self.dealer = self.make_customer("dealer@example.com", Customer.Type.DEALER,
                                         parent=self.distributor)
        self.today = timezone.localdate()

    def make_customer(self, email, customer_type, parent=None):
        role = Role.DISTRIBUTOR if customer_type == Customer.Type.DISTRIBUTOR else Role.DEALER
        user = User.objects.create_user(email=email, password=PASSWORD,
                                        full_name=email, role=role, is_active=True)
        return Customer.objects.create(
            user=user, customer_type=customer_type, parent_distributor=parent,
            company_name=email, status=Customer.Status.APPROVED, created_by=self.admin,
        )

    def rule(self, price, days_ago=30, **target):
        return PriceRule.objects.create(
            product=self.product, price=Decimal(price),
            valid_from=self.today - timedelta(days=days_ago), **target,
        )

    def price_for(self, customer):
        return get_price(self.product, customer)[0]

    def test_standard_price_when_no_rules(self):
        self.assertEqual(self.price_for(self.dealer), Decimal("1000.00"))

    def test_retail_customer_gets_standard_price(self):
        self.rule("850", customer_type="DEALER")
        self.assertEqual(get_price(self.product, None)[0], Decimal("1000.00"))

    def test_dealer_rule_applies_to_dealers_only(self):
        self.rule("850", customer_type="DEALER")
        self.assertEqual(self.price_for(self.dealer), Decimal("850.00"))
        self.assertEqual(self.price_for(self.distributor), Decimal("1000.00"))

    def test_distributor_rule_applies_to_distributors(self):
        self.rule("700", customer_type="DISTRIBUTOR")
        self.assertEqual(self.price_for(self.distributor), Decimal("700.00"))

    def test_special_price_beats_dealer_price(self):
        self.rule("850", customer_type="DEALER")
        self.rule("800", customer=self.dealer)
        self.assertEqual(self.price_for(self.dealer), Decimal("800.00"))
        self.assertEqual(get_price(self.product, self.dealer)[1],
                         "Special price for this customer")

    def test_expired_special_price_is_ignored(self):
        self.rule("850", customer_type="DEALER")
        self.rule("800", customer=self.dealer, days_ago=60)
        PriceRule.objects.filter(customer=self.dealer).update(
            valid_to=self.today - timedelta(days=1))
        self.assertEqual(self.price_for(self.dealer), Decimal("850.00"))

    def test_future_price_is_not_used_yet(self):
        PriceRule.objects.create(product=self.product, customer_type="DEALER",
                                 price=Decimal("850"),
                                 valid_from=self.today + timedelta(days=1))
        self.assertEqual(self.price_for(self.dealer), Decimal("1000.00"))

    def test_newest_valid_rule_wins(self):
        self.rule("900", days_ago=30, customer_type="DEALER")
        self.rule("870", days_ago=5, customer_type="DEALER")
        self.assertEqual(self.price_for(self.dealer), Decimal("870.00"))

    def test_rule_cannot_have_customer_and_type(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.rule("800", customer=self.dealer, customer_type="DEALER")

    def test_form_rejects_end_before_start(self):
        form = PriceRuleForm({"scope": "DEALER", "price": "850",
                              "valid_from": str(self.today),
                              "valid_to": str(self.today - timedelta(days=1))})
        self.assertFalse(form.is_valid())

    def test_form_needs_customer_for_one_customer_scope(self):
        form = PriceRuleForm({"scope": "CUSTOMER", "price": "800",
                              "valid_from": str(self.today)})
        self.assertFalse(form.is_valid())

    def test_admin_adds_price_from_page(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("products:price_add", args=[self.product.pk]), {
            "scope": "DEALER", "price": "850", "valid_from": str(self.today),
        })
        self.assertTrue(PriceRule.objects.filter(customer_type="DEALER").exists())

    def test_distributor_cannot_add_price(self):
        self.client.force_login(self.distributor.user)
        response = self.client.post(
            reverse("products:price_add", args=[self.product.pk]),
            {"scope": "DEALER", "price": "1", "valid_from": str(self.today)},
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(PriceRule.objects.exists())
