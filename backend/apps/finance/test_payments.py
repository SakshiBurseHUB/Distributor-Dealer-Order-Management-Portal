from datetime import timedelta
from decimal import Decimal
from unittest.mock import PropertyMock, patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Role, User
from apps.dispatch.picking import start_picking
from apps.dispatch.shipping import dispatch_order
from apps.inventory.models import Stock, Warehouse
from apps.network.credit import check_credit
from apps.network.models import Customer
from apps.orders.decision_services import approve_order
from apps.orders.draft_services import set_draft_item
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .models import Invoice, Payment
from .payment_services import record_payment

PASSWORD = "Test@Pass2026"  # dummy password for tests


class PaymentTests(TestCase):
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
        owner_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.owner = Customer.objects.create(
            user=owner_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin, state="Maharashtra",
            gst_number="27ABCDE1234F1Z5", address="Main Road", city="Pune", pincode="411001",
            credit_limit=Decimal("5000000.00"),
        )
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="Maharashtra")
        Stock.objects.create(warehouse=warehouse, product=product, quantity=50)
        order = create_order(self.owner, self.admin)
        set_draft_item(order.pk, product, 10)  # invoice total: 10,030.00
        submit_order(order.pk, self.owner.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        self.invoice = Invoice.objects.get(order=order)

    def pay(self, amount):
        return record_payment(self.invoice.pk, Decimal(amount), "BANK_TRANSFER", "UTR1",
                              timezone.localdate(), self.finance)

    def test_due_date_is_thirty_days_after_issue(self):
        self.assertEqual(self.invoice.due_date, timezone.localdate() + timedelta(days=30))

    def test_part_payment_leaves_a_balance(self):
        self.pay("5000")
        self.invoice.refresh_from_db()
        self.assertEqual((self.invoice.balance_due, self.invoice.payment_status),
                         (Decimal("5030.00"), "Part paid"))

    def test_full_payment_marks_invoice_paid(self):
        self.pay("10030")
        self.invoice.refresh_from_db()
        self.assertEqual((self.invoice.balance_due, self.invoice.payment_status), (Decimal("0.00"), "Paid"))

    def test_overpayment_is_refused(self):
        with self.assertRaises(ValidationError):
            self.pay("10031")
        self.assertFalse(Payment.objects.exists())

    def test_zero_or_negative_payment_is_refused(self):
        with self.assertRaises(ValidationError):
            self.pay("0")
        with self.assertRaises(ValidationError):
            self.pay("-5")

    def test_payment_after_full_payment_is_refused(self):
        self.pay("10030")
        with self.assertRaises(ValidationError):
            self.pay("1")

    def test_overdue_when_unpaid_past_due_date(self):
        Invoice.objects.filter(pk=self.invoice.pk).update(due_date=timezone.localdate() - timedelta(days=1))
        self.invoice.refresh_from_db()
        self.assertTrue(self.invoice.is_overdue)

    def test_paid_invoice_is_not_overdue(self):
        Invoice.objects.filter(pk=self.invoice.pk).update(due_date=timezone.localdate() - timedelta(days=1))
        self.pay("10030")
        self.invoice.refresh_from_db()
        self.assertFalse(self.invoice.is_overdue)

    def test_customer_outstanding_follows_payments(self):
        self.pay("4030")
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.outstanding_amount, Decimal("6000.00"))

    def test_money_owed_reduces_available_credit(self):
        self.owner.credit_limit = Decimal("20000.00")
        self.owner.save()
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.available_credit, Decimal("9970.00"))
        with self.assertRaises(ValidationError):
            check_credit(self.owner, Decimal("10000.00"))

    def test_finance_manager_records_payment_from_page(self):
        self.client.force_login(self.finance)
        self.client.post(reverse("finance:add_payment", args=[self.invoice.pk]), {
            "amount": "1000", "method": "CASH", "reference": "", "paid_on": str(timezone.localdate()),
        })
        self.assertEqual(Payment.objects.get().amount, Decimal("1000.00"))

    def test_distributor_cannot_record_payment(self):
        self.client.force_login(self.owner.user)
        response = self.client.post(reverse("finance:add_payment", args=[self.invoice.pk]), {
            "amount": "1000", "method": "CASH", "paid_on": str(timezone.localdate()),
        })
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Payment.objects.exists())

    def test_overdue_page_lists_overdue_invoice(self):
        Invoice.objects.filter(pk=self.invoice.pk).update(due_date=timezone.localdate() - timedelta(days=3))
        self.client.force_login(self.finance)
        response = self.client.get(reverse("finance:overdue"))
        self.assertContains(response, self.invoice.invoice_number)
