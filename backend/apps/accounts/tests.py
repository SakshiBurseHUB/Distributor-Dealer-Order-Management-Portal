from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .models import Role, User

PASSWORD = "Test@Pass2026"  # dummy password, used only in tests


class UserTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="Admin@Example.com", password=PASSWORD, full_name="Test Admin"
        )

    def test_superuser_role(self):
        self.assertEqual(self.admin.role, Role.SUPER_ADMIN)
        self.assertTrue(self.admin.is_staff)

    def test_password_is_hashed(self):
        self.assertNotEqual(self.admin.password, PASSWORD)
        self.assertTrue(self.admin.check_password(PASSWORD))

    def test_login_ignores_capital_letters(self):
        self.assertTrue(
            self.client.login(username="ADMIN@EXAMPLE.COM", password=PASSWORD)
        )

    def test_duplicate_email_is_rejected(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(
                email="admin@example.com", password=PASSWORD, full_name="Copy"
            )

    def test_admin_can_add_user(self):
        self.client.force_login(self.admin)
        response = self.client.post(reverse("admin:accounts_user_add"), {
            "email": "sales@example.com",
            "full_name": "Sales Person",
            "role": Role.SALES_MANAGER,
            "password1": PASSWORD,
            "password2": PASSWORD,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(email="sales@example.com").exists())

class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="ravi@example.com", password=PASSWORD,
            full_name="Ravi Kumar", role=Role.DEALER,
        )
        self.login_url = reverse("accounts:login")
        self.home_url = reverse("accounts:home")

    def log_in(self, password=PASSWORD):
        data = {"username": "ravi@example.com", "password": password}
        return self.client.post(self.login_url, data)

    def test_login_page_opens(self):
        self.assertContains(self.client.get(self.login_url), "Sign in")

    def test_home_needs_login(self):
        response = self.client.get(self.home_url)
        self.assertRedirects(response, f"{self.login_url}?next={self.home_url}")

    def test_correct_login_shows_role(self):
        self.assertRedirects(self.log_in(), self.home_url)
        self.assertContains(self.client.get(self.home_url), "Dealer")

    def test_wrong_password_shows_error(self):
        response = self.log_in("wrong-password")
        self.assertContains(response, "Email or password is incorrect.")

    def test_inactive_user_cannot_log_in(self):
        self.user.is_active = False
        self.user.save()
        self.log_in()
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, self.login_url)
        self.assertNotIn("_auth_user_id", self.client.session)

class PermissionTests(TestCase):
    def setUp(self):
        self.url = reverse("accounts:user_list")

    def log_in_as(self, role):
        person = User.objects.create_user(
            email=f"{role.lower()}@example.com", password=PASSWORD,
            full_name=role.label, role=role,
        )
        self.client.force_login(person)

    def test_visitor_goes_to_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, f"{reverse('accounts:login')}?next={self.url}")

    def test_allowed_roles_can_open(self):
        for role in (Role.SUPER_ADMIN, Role.COMPANY_ADMIN):
            self.log_in_as(role)
            self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_other_roles_are_blocked(self):
        for role in set(Role) - {Role.SUPER_ADMIN, Role.COMPANY_ADMIN}:
            self.log_in_as(role)
            self.assertEqual(self.client.get(self.url).status_code, 403)

class DashboardTests(TestCase):
    def open_home_as(self, role):
        person = User.objects.create_user(
            email=f"{role.lower()}@example.com", password=PASSWORD,
            full_name=role.label, role=role,
        )
        self.client.force_login(person)
        return self.client.get(reverse("accounts:home"))

    def test_every_role_has_cards(self):
        for role in Role:
            self.assertTrue(self.open_home_as(role).context["cards"])

    def test_admin_sees_user_counts(self):
        self.assertContains(self.open_home_as(Role.COMPANY_ADMIN), "Total users")

    def test_dealer_cannot_see_admin_data(self):
        response = self.open_home_as(Role.DEALER)
        self.assertNotContains(response, "Total users")
        self.assertNotContains(response, reverse("accounts:user_list"))
