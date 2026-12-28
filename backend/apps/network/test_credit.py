from decimal import Decimal
from unittest.mock import PropertyMock, patch

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.core.models import AuditLog

from .credit import check_credit, set_credit_limit
from .models import Customer

PASSWORD = "Test@Pass2026"  # dummy password for tests


class CreditLimitTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="admin@example.com", password=PASSWORD,
            full_name="Company Admin", role=Role.COMPANY_ADMIN,
        )
        user = User.objects.create_user(
            email="amit@example.com", password=PASSWORD,
            full_name="Amit", role=Role.DISTRIBUTOR, is_active=True,
        )
        self.customer = Customer.objects.create(
            user=user, customer_type=Customer.Type.DISTRIBUTOR,
            company_name="Shree Electricals", status=Customer.Status.APPROVED,
            created_by=self.admin,
        )
        self.url = reverse("network:credit_limit", args=[self.customer.pk])

    def refresh(self):
        self.customer.refresh_from_db()

    def test_admin_sets_limit(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, {"credit_limit": "50000"})
        self.refresh()
        self.assertEqual(self.customer.credit_limit, Decimal("50000.00"))

    def test_negative_limit_is_rejected(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, {"credit_limit": "-5"})
        self.refresh()
        self.assertEqual(self.customer.credit_limit, Decimal("0.00"))

    def test_distributor_cannot_set_limit(self):
        self.client.force_login(self.customer.user)
        response = self.client.post(self.url, {"credit_limit": "99999"})
        self.assertEqual(response.status_code, 403)
        self.refresh()
        self.assertEqual(self.customer.credit_limit, Decimal("0.00"))

    def test_available_credit_equals_limit_when_nothing_owed(self):
        set_credit_limit(self.customer.pk, "50000")
        self.refresh()
        self.assertEqual(self.customer.available_credit, Decimal("50000.00"))

    def test_large_order_is_blocked(self):
        set_credit_limit(self.customer.pk, "10000")
        self.refresh()
        with self.assertRaises(ValidationError):
            check_credit(self.customer, Decimal("12000"))

    def test_order_within_credit_is_allowed(self):
        set_credit_limit(self.customer.pk, "10000")
        self.refresh()
        check_credit(self.customer, Decimal("8000"))  # no error

    def test_limit_cannot_go_below_amount_owed(self):
        with patch.object(Customer, "outstanding_amount", new_callable=PropertyMock,
                          return_value=Decimal("5000")):
            with self.assertRaises(ValidationError):
                set_credit_limit(self.customer.pk, "3000")
        self.refresh()
        self.assertEqual(self.customer.credit_limit, Decimal("0.00"))

    def test_change_is_audited(self):
        self.client.force_login(self.admin)
        self.client.post(self.url, {"credit_limit": "20000"})
        self.assertTrue(AuditLog.objects.filter(
            target__startswith="Credit limit of").exists())
