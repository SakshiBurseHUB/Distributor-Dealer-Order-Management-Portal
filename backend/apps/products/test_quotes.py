from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.network.models import Customer

from .models import Category, PriceRule, Product, QuantityDiscount
from .quotes import quote_price

PASSWORD = "Test@Pass2026"  # dummy password for tests


class QuoteTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.today = timezone.localdate()
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("1000.00"), gst_percent=18, minimum_order_quantity=1,
        )
        distributor_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=distributor_user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name="Shree", status=Customer.Status.APPROVED, created_by=self.admin,
        )
        dealer_user = User.objects.create_user(
            email="dealer@example.com", password=PASSWORD,
            full_name="Dealer", role=Role.DEALER, is_active=True,
        )
        self.dealer = Customer.objects.create(
            user=dealer_user, customer_type=Customer.Type.DEALER,
            parent_distributor=self.distributor, company_name="Om Traders",
            status=Customer.Status.APPROVED, created_by=self.admin,
        )

    def test_retail_quote_with_gst(self):
        quote = quote_price(self.product, None, 10)
        self.assertEqual((quote.subtotal, quote.gst_amount, quote.total),
                         (Decimal("10000.00"), Decimal("1800.00"), Decimal("11800.00")))

    def test_quantity_discount_is_applied_in_quote(self):
        QuantityDiscount.objects.create(product=self.product, min_quantity=50,
                                        discount_percent=Decimal("5"),
                                        valid_from=self.today - timedelta(days=1))
        quote = quote_price(self.product, None, 50)
        self.assertEqual(quote.unit_price, Decimal("950.00"))
        self.assertEqual(quote.total, Decimal("56050.00"))

    def test_dealer_price_is_used_in_quote(self):
        PriceRule.objects.create(product=self.product, customer_type="DEALER",
                                 price=Decimal("850"), valid_from=self.today - timedelta(days=1))
        quote = quote_price(self.product, self.dealer, 1)
        self.assertEqual(quote.price_source, "Dealer price")
        self.assertEqual(quote.total, Decimal("1003.00"))

    def test_money_is_rounded_to_paise(self):
        self.product.standard_price = Decimal("33.33")
        self.product.gst_percent = 5
        self.product.save()
        quote = quote_price(self.product, None, 3)
        self.assertEqual((quote.subtotal, quote.gst_amount, quote.total),
                         (Decimal("99.99"), Decimal("5.00"), Decimal("104.99")))

    def test_below_minimum_order_quantity_is_blocked(self):
        self.product.minimum_order_quantity = 50
        self.product.save()
        with self.assertRaises(ValidationError):
            quote_price(self.product, None, 10)

    def test_discontinued_product_is_blocked(self):
        self.product.is_active = False
        self.product.save()
        with self.assertRaises(ValidationError):
            quote_price(self.product, None, 1)

    def test_pending_customer_is_blocked(self):
        self.dealer.status = Customer.Status.PENDING
        self.dealer.save()
        with self.assertRaises(ValidationError):
            quote_price(self.product, self.dealer, 1)

    def test_zero_quantity_is_blocked(self):
        with self.assertRaises(ValidationError):
            quote_price(self.product, None, 0)

    def test_price_check_page_shows_total(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("products:price_check", args=[self.product.pk]), {"quantity": "10"})
        self.assertContains(response, "11800.00")

    def test_price_check_page_shows_minimum_error(self):
        self.product.minimum_order_quantity = 50
        self.product.save()
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("products:price_check", args=[self.product.pk]), {"quantity": "10"})
        self.assertContains(response, "Minimum order quantity")

    def test_distributor_cannot_open_price_check(self):
        self.client.force_login(self.distributor.user)
        response = self.client.get(reverse("products:price_check", args=[self.product.pk]))
        self.assertEqual(response.status_code, 403)
