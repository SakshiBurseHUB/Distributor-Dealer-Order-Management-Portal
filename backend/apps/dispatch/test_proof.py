import shutil
import tempfile
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.inventory.models import Stock, Warehouse
from apps.network.models import Customer
from apps.orders.decision_services import approve_order
from apps.orders.draft_services import set_draft_item
from apps.orders.models import OrderStatus as S
from apps.orders.services import create_order
from apps.orders.submit_services import submit_order
from apps.products.models import Category, Product

from .models import ProofOfDelivery
from .picking import start_picking
from .shipping import dispatch_order, update_delivery

PASSWORD = "Test@Pass2026"  # dummy password for tests
PNG = b"\x89PNG\r\n\x1a\n" + b"signed proof"


class ProofTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.override = override_settings(DELIVERY_PROOF_ROOT=self.temp_dir)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.temp_dir, True)

        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.manager = User.objects.create_user(
            email="wh@example.com", password=PASSWORD,
            full_name="Warehouse Manager", role=Role.WAREHOUSE_MANAGER, is_active=True,
        )
        dist_user = User.objects.create_user(
            email="dist@example.com", password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.distributor = Customer.objects.create(
            user=dist_user, customer_type=Customer.Type.DISTRIBUTOR, company_name="Shree",
            status=Customer.Status.APPROVED, created_by=self.admin,
            credit_limit=Decimal("5000000.00"),
        )
        product = Product.objects.create(
            sku="LED-9W", name="LED Bulb 9W", category=Category.objects.create(name="Lighting"),
            standard_price=Decimal("850.00"), gst_percent=18,
        )
        warehouse = Warehouse.objects.create(code="PUNE-01", name="Pune", city="Pune", state="MH")
        Stock.objects.create(warehouse=warehouse, product=product, quantity=20)

        order = create_order(self.distributor, self.admin)
        set_draft_item(order.pk, product, 10)
        submit_order(order.pk, self.distributor.user)
        approve_order(order.pk, self.admin)
        start_picking(order.pk, self.manager)
        self.order = order
        self.shipment = dispatch_order(order.pk, "Bluepeak", "TRK-1", self.manager)
        update_delivery(self.shipment.pk, "in_transit", self.manager)

    def upload(self, content=PNG, name="signed.png", received="Amit Patil", user=None):
        self.client.force_login(user or self.manager)
        file = SimpleUploadedFile(name, content, content_type="image/png")
        return self.client.post(reverse("dispatch:proof", args=[self.shipment.pk]),
                                {"received_by_name": received, "file": file})

    def test_delivered_needs_a_proof(self):
        with self.assertRaises(ValidationError):
            update_delivery(self.shipment.pk, "delivered", self.manager)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, S.IN_TRANSIT)

    def test_proof_upload_then_delivered(self):
        self.upload()
        update_delivery(self.shipment.pk, "delivered", self.manager)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, S.DELIVERED)

    def test_proof_is_saved_privately_under_a_random_name(self):
        self.upload()
        proof = ProofOfDelivery.objects.get()
        self.assertNotEqual(proof.stored_name, "signed.png")
        self.assertTrue((Path(self.temp_dir) / str(self.shipment.pk) / proof.stored_name).is_file())

    def test_renamed_program_is_rejected(self):
        self.upload(content=b"MZ\x90\x00 program", name="proof.png")
        self.assertFalse(ProofOfDelivery.objects.exists())

    def test_second_proof_is_refused(self):
        self.upload()
        self.upload(name="again.png")
        self.assertEqual(ProofOfDelivery.objects.count(), 1)

    def test_receiver_name_is_required(self):
        self.upload(received="   ")
        self.assertFalse(ProofOfDelivery.objects.exists())

    def test_challan_lists_items(self):
        self.client.force_login(self.manager)
        response = self.client.get(reverse("dispatch:challan", args=[self.shipment.pk]))
        self.assertContains(response, "LED-9W")
        self.assertContains(response, self.shipment.shipment_number)

    def test_admin_can_open_the_proof_file(self):
        self.upload()
        proof = ProofOfDelivery.objects.get()
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dispatch:proof_file", args=[proof.pk]))
        self.assertEqual(response.status_code, 200)

    def test_distributor_cannot_upload_or_view_proof(self):
        self.upload()
        proof = ProofOfDelivery.objects.get()
        self.client.force_login(self.distributor.user)
        self.assertEqual(self.client.get(reverse("dispatch:proof", args=[self.shipment.pk])).status_code, 403)
        self.assertEqual(self.client.get(reverse("dispatch:proof_file", args=[proof.pk])).status_code, 403)
        self.assertEqual(self.upload(user=self.distributor.user).status_code, 403)
