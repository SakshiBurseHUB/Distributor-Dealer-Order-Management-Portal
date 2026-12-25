from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone

from .managers import UserManager

phone_validator = RegexValidator(r"^\+?\d{10,14}$", "Enter a valid phone number.")


class Role(models.TextChoices):
    SUPER_ADMIN = "SUPER_ADMIN", "Super Admin"
    COMPANY_ADMIN = "COMPANY_ADMIN", "Company Admin"
    SALES_MANAGER = "SALES_MANAGER", "Sales Manager"
    DISTRIBUTOR = "DISTRIBUTOR", "Distributor"
    DEALER = "DEALER", "Dealer"
    WAREHOUSE_MANAGER = "WAREHOUSE_MANAGER", "Warehouse Manager"
    FINANCE_MANAGER = "FINANCE_MANAGER", "Finance Manager"


class User(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField("email address", unique=True)
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=15, blank=True, validators=[phone_validator])
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.DEALER)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(role__in=Role.values),
                name="accounts_user_valid_role",
            )
        ]

            # Roles that can view the user list (Super Admin is always allowed)
    USER_LIST_ROLES = (Role.COMPANY_ADMIN,)

    def has_role(self, *roles):
        return self.role == Role.SUPER_ADMIN or self.role in roles

    @property
    def can_view_users(self):
        return self.has_role(*self.USER_LIST_ROLES)

    @property
    def can_manage_network(self):
        return self.has_role(Role.COMPANY_ADMIN)

    def save(self, *args, **kwargs):
        self.email = self.email.lower()
        super().save(*args, **kwargs)

    def get_full_name(self):
        return self.full_name

    def get_short_name(self):
        return self.full_name

    def __str__(self):
        return f"{self.full_name} ({self.email})"