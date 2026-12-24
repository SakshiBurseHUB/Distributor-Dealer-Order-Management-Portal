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