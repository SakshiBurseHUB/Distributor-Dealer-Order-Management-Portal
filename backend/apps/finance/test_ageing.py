from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.dispatch.picking import start_picking
from apps.dispatch.shipping import dispatch_order
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.orders.decision_services import approve_order
from apps.orders.draft_services import set_draft_item
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .ageing import ageing_report, bucket_for
from .models import Invoice

PASSWORD = "Test@Pass2026"  # dummy password for tests


class AgeingTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.manager = User.objects.create_user(
            email="wh@example.com", password=PASSWORD,
            full_name="Warehouse Manager", role=Role.WAREHOUSE_MANAGER, is_active=True,
        )
        self.finance = User.objects.create_user(
            email="fin@example.com", password=PASSWORD,
            full_name="Finance Manager", role=Role.FINANCE_MANAGER, is_active=True,
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        self.warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="Maharashtra")
        Stock.objects.create(warehouse=self.warehouse, product=self.product, quantity=500)
        self.today = timezone.localdate()

    def customer(self, email, name):
        user = User.objects.create_user(email=email, password=PASSWORD, full_name=name,
                                        role=Role.DISTRIBUTOR, is_active=True)
        return Customer.objects.create(
            user=user, customer_type=Customer.Type.DISTRIBUTOR, company_name=name,
            status=Customer.Status.APPROVED, created_by=self.admin, state="Maharashtra",
            credit_limit=Decimal("5000000.00"),
        )

    def invoice_for(self, customer, days_past_due):
        order = create_order(customer, self.admin)
        set_draft_item(order.pk, self.product, 1)  # 1,003.00 each
        submit_order(order.pk, customer.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        invoice = Invoice.objects.get(order=order)
        Invoice.objects.filter(pk=invoice.pk).update(
            due_date=self.today - timedelta(days=days_past_due))
        return invoice

    def test_bucket_boundaries(self):
        self.assertEqual(bucket_for(-5), "Not yet due")
        self.assertEqual(bucket_for(0), "Not yet due")
        self.assertEqual(bucket_for(1), "1-30 days")
        self.assertEqual(bucket_for(30), "1-30 days")
        self.assertEqual(bucket_for(31), "31-60 days")
        self.assertEqual(bucket_for(61), "61-90 days")
        self.assertEqual(bucket_for(91), "Over 90 days")

    def test_invoices_fall_into_the_right_bands(self):
        shree = self.customer("shree@example.com", "Shree")
        self.invoice_for(shree, -10)
        self.invoice_for(shree, 10)
        self.invoice_for(shree, 45)
        self.invoice_for(shree, 75)
        self.invoice_for(shree, 120)
        totals = ageing_report(self.today)["totals"]
        self.assertTrue(all(totals[label] == Decimal("1003.00") for label in totals))

    def test_paid_invoices_are_left_out(self):
        shree = self.customer("shree@example.com", "Shree")
        invoice = self.invoice_for(shree, 50)
        Invoice.objects.filter(pk=invoice.pk).update(due_date=self.today - timedelta(days=50))
        from .payment_services import record_payment
        record_payment(invoice.pk, Decimal("1003.00"), "CASH", "", self.today, self.finance)
        self.assertEqual(ageing_report(self.today)["grand_total"], Decimal("0.00"))

    def test_customer_rows_add_up(self):
        shree = self.customer("shree@example.com", "Shree")
        self.invoice_for(shree, 10)
        self.invoice_for(shree, 40)
        row = ageing_report(self.today)["customers"][0]
        self.assertEqual(row["total"], Decimal("2006.00"))
        self.assertEqual(row["customer"].company_name, "Shree")

    def test_finance_manager_sees_the_report(self):
        shree = self.customer("shree@example.com", "Shree")
        self.invoice_for(shree, 10)
        self.client.force_login(self.finance)
        response = self.client.get(reverse("finance:ageing"))
        self.assertContains(response, "Shree")

    def test_distributor_cannot_see_the_report(self):
        shree = self.customer("shree@example.com", "Shree")
        self.client.force_login(shree.user)
        self.assertEqual(self.client.get(reverse("finance:ageing")).status_code, 403)
