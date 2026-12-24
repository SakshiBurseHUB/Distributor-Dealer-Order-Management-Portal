from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User

from .models import AuditLog

PASSWORD = "Test@Pass2026"  # dummy password for tests


class AuditLogTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="admin@example.com", password=PASSWORD, full_name="Admin"
        )

    def sign_in(self, password):
        data = {"username": self.admin.email, "password": password}
        self.client.post(reverse("accounts:login"), data)

    def test_login_is_recorded(self):
        self.sign_in(PASSWORD)
        self.assertTrue(AuditLog.objects.filter(action="LOGIN").exists())

    def test_failed_login_is_recorded(self):
        self.sign_in("wrong-password")
        log = AuditLog.objects.get(action="LOGIN_FAILED")
        self.assertEqual(log.user_email, self.admin.email)

    def test_logout_is_recorded(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("accounts:logout"))
        self.assertTrue(AuditLog.objects.filter(action="LOGOUT").exists())

    def test_new_user_is_recorded(self):
        self.client.force_login(self.admin)
        self.client.post(reverse("admin:accounts_user_add"), {
            "email": "new@example.com", "full_name": "New User",
            "role": Role.DEALER, "password1": PASSWORD, "password2": PASSWORD,
        })
        self.assertTrue(
            AuditLog.objects.filter(target="User: new@example.com").exists()
        )