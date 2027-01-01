from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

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

from .models import Invoice
from .services import create_invoice

PASSWORD = "Test@Pass2026"  # dummy password for tests


class InvoiceTests(TestCase):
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
        dist_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=dist_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin, state="Maharashtra",
            gst_number="27ABCDE1234F1Z5", address="Main Road", city="Pune", pincode="411001",
            credit_limit=Decimal("5000000.00"),
        )
        self.product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="Maharashtra")
        Stock.objects.create(warehouse=warehouse, product=self.product, quantity=50)

    def dispatched_order(self, quantity=10):
        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, self.product, quantity)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        order.refresh_from_db()
        return order

    def test_invoice_is_issued_at_dispatch_with_a_number(self):
        order = self.dispatched_order()
        invoice = Invoice.objects.get(order=order)
        self.assertTrue(invoice.invoice_number.startswith("INV-"))

    def test_same_state_splits_gst_into_cgst_and_sgst(self):
        order = self.dispatched_order(10)  # 8,500 taxable, 18% GST = 1,530
        invoice = Invoice.objects.get(order=order)
        self.assertEqual((invoice.taxable_amount, invoice.cgst_total, invoice.sgst_total,
                          invoice.igst_total), (Decimal("8500.00"), Decimal("765.00"),
                                                Decimal("765.00"), Decimal("0.00")))
        self.assertEqual(invoice.grand_total, order.grand_total)

    def test_other_state_uses_igst(self):
        self.distributor.state = "Karnataka"
        self.distributor.save()
        order = self.dispatched_order(10)
        invoice = Invoice.objects.get(order=order)
        self.assertEqual((invoice.cgst_total, invoice.sgst_total, invoice.igst_total),
                         (Decimal("0.00"), Decimal("0.00"), Decimal("1530.00")))
        self.assertEqual(invoice.grand_total, order.grand_total)

    def test_invoice_values_do_not_change_later(self):
        order = self.dispatched_order(10)
        invoice = Invoice.objects.get(order=order)
        self.distributor.state = "Karnataka"
        self.distributor.save()
        invoice.refresh_from_db()
        self.assertEqual(invoice.place_of_supply, "Maharashtra")
        self.assertEqual(invoice.igst_total, Decimal("0.00"))

    def test_only_one_invoice_per_order(self):
        order = self.dispatched_order()
        again = create_invoice(order, self.admin)
        self.assertEqual(Invoice.objects.filter(order=order).count(), 1)
        self.assertEqual(again, Invoice.objects.get(order=order))

    def test_finance_manager_sees_invoice_page(self):
        order = self.dispatched_order()
        invoice = Invoice.objects.get(order=order)
        self.client.force_login(self.finance)
        response = self.client.get(reverse("finance:invoice_detail", args=[invoice.pk]))
        self.assertContains(response, invoice.invoice_number)
        self.assertContains(response, "LED-9W")

    def test_distributor_cannot_open_invoices(self):
        self.dispatched_order()
        self.client.force_login(self.distributor.user)
        self.assertEqual(self.client.get(reverse("finance:invoice_list")).status_code, 403)
