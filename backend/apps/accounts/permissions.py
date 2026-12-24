from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class RoleRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """Allow a page only to the roles in allowed_roles."""

    allowed_roles = ()

    def test_func(self):
        return self.request.user.has_role(*self.allowed_roles)