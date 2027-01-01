from datetime import timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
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

from .credit_services import issue_credit_note
from .models import CreditNote, Invoice
from .payment_services import record_payment

PASSWORD = "Test@Pass2026"  # dummy password for tests


class CreditNoteTests(TestCase):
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
        set_draft_item(order.pk, product, 10)  # invoice total 10,030.00
        submit_order(order.pk, self.owner.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        self.invoice = Invoice.objects.get(order=order)

    def credit(self, amount, reason="Goods returned"):
        return issue_credit_note(self.invoice.pk, Decimal(amount), reason, self.finance)

    def test_credit_note_reduces_the_balance(self):
        self.credit("1030")
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.balance_due, Decimal("9000.00"))

    def test_credit_note_has_its_own_number(self):
        note = self.credit("100")
        self.assertTrue(note.credit_note_number.startswith("CN-"))
        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.grand_total, Decimal("10030.00"))  # invoice unchanged

    def test_parts_add_up_to_the_amount(self):
        note = self.credit("1180.00")
        total = note.taxable_part + note.cgst_part + note.sgst_part + note.igst_part
        self.assertEqual(total, note.amount)
        self.assertEqual(note.taxable_part, Decimal("1000.00"))  # 1180 / 1.18

    def test_credit_notes_cannot_exceed_the_invoice_value(self):
        self.credit("5000")
        with self.assertRaises(ValidationError):
            self.credit("6000")  # 5,000 + 6,000 is more than 10,030

    def test_credit_note_needs_a_reason(self):
        with self.assertRaises(ValidationError):
            self.credit("100", reason="  ")

    def test_zero_credit_note_is_refused(self):
        with self.assertRaises(ValidationError):
            self.credit("0")
        self.assertFalse(CreditNote.objects.exists())

    def test_credit_after_payment_can_settle_the_invoice(self):
        record_payment(self.invoice.pk, Decimal("5000"), "CHEQUE", "C1",
                       timezone.localdate(), self.finance)
        self.credit("5030")
        self.invoice.refresh_from_db()
        self.assertEqual((self.invoice.balance_due, self.invoice.payment_status), (Decimal("0.00"), "Paid"))

    def test_customer_outstanding_drops_after_credit(self):
        self.credit("1030")
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.outstanding_amount, Decimal("9000.00"))

    def test_finance_manager_issues_credit_from_page(self):
        self.client.force_login(self.finance)
        self.client.post(reverse("finance:add_credit_note", args=[self.invoice.pk]),
                         {"amount": "500", "reason": "Damaged"})
        self.assertEqual(CreditNote.objects.get().amount, Decimal("500.00"))

    def test_distributor_cannot_issue_credit(self):
        self.client.force_login(self.owner.user)
        response = self.client.post(reverse("finance:add_credit_note", args=[self.invoice.pk]),
                                    {"amount": "500", "reason": "Damaged"})
        self.assertEqual(response.status_code, 403)
        self.assertFalse(CreditNote.objects.exists())
