from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import Customer

PASSWORD = "Test@Pass2026"  # dummy password for tests


class DistributorTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.client.force_login(self.admin)
        self.url = reverse("network:distributor_add")

    def register(self, **changes):
        data = {
            "company_name": "Shree Electricals", "gst_number": "27ABCDE1234F1Z5",
            "contact_person": "Amit Patil", "email": "amit@example.com",
            "phone": "9876543210", "password1": PASSWORD, "password2": PASSWORD,
            "address": "Main Road", "city": "Pune", "state": "Maharashtra",
            "pincode": "411001",
        }
        data.update(changes)
        return self.client.post(self.url, data)

    def test_registration_is_pending(self):
        self.register()
        customer = Customer.objects.get()
        self.assertTrue(customer.code.startswith("DST-"))
        self.assertEqual(customer.status, Customer.Status.PENDING)
        self.assertFalse(customer.user.is_active)

    def test_duplicate_gst_is_rejected(self):
        self.register()
        response = self.register(gst_number="27abcde1234f1z5", email="b@example.com")
        self.assertContains(response, "This GST number is already registered.")
        self.assertEqual(Customer.objects.count(), 1)

    def test_wrong_gst_is_rejected(self):
        self.register(gst_number="12345")
        self.assertEqual(Customer.objects.count(), 0)

    def test_pending_distributor_cannot_log_in(self):
        self.register()
        self.assertFalse(
            self.client.login(username="amit@example.com", password=PASSWORD)
        )

    def test_dealer_role_is_blocked(self):
        dealer = User.objects.create_user(
            email="d@example.com", password=PASSWORD, full_name="Dealer"
        )
        self.client.force_login(dealer)
        self.assertEqual(self.client.get(self.url).status_code, 403)

    def test_dealer_needs_a_distributor(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Customer.objects.create(
                user=self.admin, customer_type=Customer.Type.DEALER,
                company_name="No Parent", created_by=self.admin,
            )
