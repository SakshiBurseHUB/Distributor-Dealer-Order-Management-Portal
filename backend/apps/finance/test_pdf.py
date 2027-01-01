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
from .pdf import build_invoice_pdf

PASSWORD = "Test@Pass2026"  # dummy password for tests


class InvoicePdfTests(TestCase):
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
        other_user = User.objects.create_user(
            email="other@example.com", password=PASSWORD,
            full_name="Other", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.other = Customer.objects.create(
            user=other_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Other",
            status=Customer.Status.APPROVED, created_by=self.admin,
        )
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="Maharashtra")
        Stock.objects.create(warehouse=warehouse, product=product, quantity=50)

        order = create_order(self.owner, self.admin)
        set_draft_item(order.pk, product, 10)
        submit_order(order.pk, self.owner.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        dispatch_order(order.pk, "Bluepeak", "", self.manager)
        self.invoice = Invoice.objects.get(order=order)

    def pdf_url(self):
        return reverse("finance:invoice_pdf", args=[self.invoice.pk])

    def test_pdf_is_a_real_pdf_file(self):
        data = build_invoice_pdf(self.invoice)
        self.assertTrue(data.startswith(b"%PDF-"))
        self.assertGreater(len(data), 1000)

    def test_admin_downloads_the_pdf(self):
        self.client.force_login(self.admin)
        response = self.client.get(self.pdf_url())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(f'{self.invoice.invoice_number}.pdf', response["Content-Disposition"])

    def test_finance_manager_downloads_the_pdf(self):
        self.client.force_login(self.finance)
        self.assertEqual(self.client.get(self.pdf_url()).status_code, 200)

    def test_owner_downloads_own_invoice(self):
        self.client.force_login(self.owner.user)
        self.assertEqual(self.client.get(self.pdf_url()).status_code, 200)

    def test_other_customer_cannot_download(self):
        self.client.force_login(self.other.user)
        self.assertEqual(self.client.get(self.pdf_url()).status_code, 403)

    def test_warehouse_manager_cannot_download(self):
        self.client.force_login(self.manager)
        self.assertEqual(self.client.get(self.pdf_url()).status_code, 403)

    def test_visitor_is_sent_to_login(self):
        response = self.client.get(self.pdf_url())
        self.assertEqual(response.status_code, 302)
