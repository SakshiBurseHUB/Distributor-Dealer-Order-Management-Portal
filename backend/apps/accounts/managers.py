from django.contrib.auth.base_user import BaseUserManager


class UserManager(BaseUserManager):
    """Creates users who log in with email."""

    use_in_migrations = True

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required.")
        user = self.model(email=email, **extra_fields)
        user.set_password(password)  # stores a hash, not the password
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.update(is_staff=True, is_superuser=True, role="SUPER_ADMIN")
        return self.create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        # Login works with capital or small letters
        return self.get(email__iexact=email)