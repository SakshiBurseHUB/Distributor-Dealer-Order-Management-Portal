"""Data-level access tests: each user sees only what their role allows."""

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.network.models import Customer

PASSWORD = "Test@Pass2026"  # dummy password for tests


class AccessTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        # Distributor A, with one dealer
        self.dist_a = self.make_distributor("a@example.com", "Distributor A")
        self.dealer_a = self.make_dealer("dealer-a@example.com", "Dealer A", self.dist_a)
        # Distributor B, with one dealer
        self.dist_b = self.make_distributor("b@example.com", "Distributor B")
        self.dealer_b = self.make_dealer("dealer-b@example.com", "Dealer B", self.dist_b)

    def make_distributor(self, email, company):
        user = User.objects.create_user(
            email=email, password=PASSWORD, full_name=company,
            role=Role.DISTRIBUTOR, is_active=True,
        )
        return Customer.objects.create(
            user=user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name=company, status=Customer.Status.APPROVED,
            created_by=self.admin,
        )

    def make_dealer(self, email, company, distributor):
        user = User.objects.create_user(
            email=email, password=PASSWORD, full_name=company,
            role=Role.DEALER, is_active=True,
        )
        return Customer.objects.create(
            user=user, customer_type=Customer.Type.DEALER,
            parent_distributor=distributor, company_name=company,
            status=Customer.Status.APPROVED, created_by=self.admin,
        )

    def status_of(self, response):
        return response.status_code

    # Distributors

    def test_distributor_cannot_open_distributor_list(self):
        self.client.force_login(self.dist_a.user)
        response = self.client.get(reverse("network:distributor_list"))
        self.assertEqual(self.status_of(response), 403)

    def test_distributor_cannot_open_another_distributor(self):
        self.client.force_login(self.dist_a.user)
        url = reverse("network:distributor_detail", args=[self.dist_b.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 403)

    def test_distributor_sees_only_own_dealers(self):
        self.client.force_login(self.dist_a.user)
        response = self.client.get(reverse("network:dealer_list"))
        self.assertContains(response, "Dealer A")
        self.assertNotContains(response, "Dealer B")

    def test_distributor_cannot_open_other_dealer(self):
        self.client.force_login(self.dist_a.user)
        url = reverse("network:dealer_detail", args=[self.dealer_b.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 404)

    def test_distributor_cannot_change_other_dealer_status(self):
        self.client.force_login(self.dist_a.user)
        url = reverse("network:dealer_status", args=[self.dealer_b.pk])
        self.assertEqual(self.status_of(self.client.post(url, {"action": "approve"})), 403)
        self.dealer_b.refresh_from_db()
        self.assertEqual(self.dealer_b.status, Customer.Status.APPROVED)

    def test_distributor_cannot_open_other_distributor_documents(self):
        self.client.force_login(self.dist_a.user)
        url = reverse("network:documents", args=[self.dist_b.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 404)

    def test_distributor_cannot_set_credit_limit(self):
        self.client.force_login(self.dist_a.user)
        url = reverse("network:credit_limit", args=[self.dealer_a.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 403)

    # Dealers

    def test_dealer_cannot_open_dealer_list(self):
        self.client.force_login(self.dealer_a.user)
        self.assertEqual(self.status_of(self.client.get(reverse("network:dealer_list"))), 403)

    def test_dealer_cannot_open_documents(self):
        self.client.force_login(self.dealer_a.user)
        url = reverse("network:documents", args=[self.dist_a.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 403)

    def test_dealer_cannot_set_credit_limit(self):
        self.client.force_login(self.dealer_a.user)
        url = reverse("network:credit_limit", args=[self.dealer_a.pk])
        self.assertEqual(self.status_of(self.client.post(url, {"credit_limit": "100"})), 403)

    def test_dealer_cannot_see_admin_only_pages(self):
        self.client.force_login(self.dealer_a.user)
        url = reverse("network:distributor_list")
        self.assertEqual(self.status_of(self.client.get(url)), 403)

    # Visitors and admin

    def test_visitor_is_sent_to_login(self):
        response = self.client.get(reverse("network:distributor_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login/", response["Location"])

    def test_admin_can_see_all_distributors_and_dealers(self):
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("network:distributor_list")), "Distributor B")
        self.assertContains(self.client.get(reverse("network:dealer_list")), "Dealer B")

    def test_admin_can_open_any_dealer(self):
        self.client.force_login(self.admin)
        url = reverse("network:dealer_detail", args=[self.dealer_b.pk])
        self.assertEqual(self.status_of(self.client.get(url)), 200)

    def test_inactive_distributor_cannot_log_in(self):
        self.dist_a.user.is_active = False
        self.dist_a.user.save()
        self.assertFalse(self.client.login(username="a@example.com", password=PASSWORD))
