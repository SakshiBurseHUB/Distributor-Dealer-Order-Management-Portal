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


class DistributorStatusTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.login_user = User.objects.create_user(
            email="amit@example.com", password=PASSWORD,
            full_name="Amit", role=Role.DISTRIBUTOR, is_active=False,
        )
        self.customer = Customer.objects.create(
            user=self.login_user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name="Shree Electricals", created_by=self.admin,
        )
        self.client.force_login(self.admin)
        self.url = reverse("network:distributor_status", args=[self.customer.pk])

    def act(self, action, note=""):
        self.client.post(self.url, {"action": action, "note": note})
        self.customer.refresh_from_db()
        self.login_user.refresh_from_db()

    def test_approve_activates_login(self):
        self.act("approve")
        self.assertEqual(self.customer.status, "APPROVED")
        self.assertTrue(self.login_user.is_active)
        self.assertEqual(self.customer.history.count(), 1)

    def test_reject_needs_a_reason(self):
        self.act("reject")
        self.assertEqual(self.customer.status, "PENDING")
        self.act("reject", "Wrong documents")
        self.assertEqual(self.customer.status, "REJECTED")

    def test_suspend_and_reactivate(self):
        self.act("approve")
        self.act("suspend", "Payment overdue")
        self.assertFalse(self.login_user.is_active)
        self.act("reactivate")
        self.assertTrue(self.login_user.is_active)

    def test_wrong_action_changes_nothing(self):
        self.act("suspend", "Not approved yet")
        self.assertEqual(self.customer.status, "PENDING")

    def test_get_request_is_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_distributor_cannot_change_status(self):
        self.act("approve")
        self.client.force_login(self.login_user)
        response = self.client.post(self.url, {"action": "approve"})
        self.assertEqual(response.status_code, 403)

    def test_detail_page_opens(self):
        url = reverse("network:distributor_detail", args=[self.customer.pk])
        self.assertContains(self.client.get(url), "Shree Electricals")


class DealerTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        self.first = self.make_distributor("one@example.com")
        self.second = self.make_distributor("two@example.com")

    def make_distributor(self, email, status=Customer.Status.APPROVED):
        user = User.objects.create_user(
            email=email, password=PASSWORD,
            full_name="Distributor", role=Role.DISTRIBUTOR,
        )
        return Customer.objects.create(
            user=user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name=email, status=status, created_by=self.admin,
        )

    def add_dealer(self, distributor):
        self.client.force_login(distributor.user)
        data = {
            "company_name": "Om Traders", "gst_number": "",
            "contact_person": "Ravi", "email": "ravi@example.com",
            "phone": "9876543210", "password1": PASSWORD, "password2": PASSWORD,
            "address": "Station Road", "city": "Pune", "state": "Maharashtra",
            "pincode": "411001",
        }
        return self.client.post(reverse("network:dealer_add"), data)

    def dealer(self):
        return Customer.objects.get(customer_type=Customer.Type.DEALER)

    def approve(self):
        url = reverse("network:dealer_status", args=[self.dealer().pk])
        return self.client.post(url, {"action": "approve"})

    def test_dealer_is_mapped_to_distributor(self):
        self.add_dealer(self.first)
        self.assertEqual(self.dealer().parent_distributor, self.first)
        self.assertTrue(self.dealer().code.startswith("DLR-"))
        self.assertFalse(self.dealer().user.is_active)

    def test_other_distributor_cannot_see_dealer(self):
        self.add_dealer(self.first)
        self.client.force_login(self.second.user)
        response = self.client.get(reverse("network:dealer_list"))
        self.assertNotContains(response, "Om Traders")
        url = reverse("network:dealer_detail", args=[self.dealer().pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_pending_distributor_cannot_add_dealer(self):
        pending = self.make_distributor("new@example.com", Customer.Status.PENDING)
        self.assertEqual(self.add_dealer(pending).status_code, 403)

    def test_admin_approves_dealer(self):
        self.add_dealer(self.first)
        self.client.force_login(self.admin)
        self.approve()
        self.assertEqual(self.dealer().status, "APPROVED")

    def test_distributor_cannot_approve_own_dealer(self):
        self.add_dealer(self.first)
        self.assertEqual(self.approve().status_code, 403)
