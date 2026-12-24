from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import render

from .forms import EmailLoginForm
from django.views.generic import ListView

from .models import User
from .permissions import RoleRequiredMixin
from .services import get_dashboard_cards


class UserLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True


@login_required
def home(request):
    context = {"cards": get_dashboard_cards(request.user)}
    return render(request, "accounts/home.html", context)

class UserListView(RoleRequiredMixin, ListView):
    allowed_roles = User.USER_LIST_ROLES
    model = User
    template_name = "accounts/user_list.html"
    context_object_name = "users"
    ordering = ["full_name", "email"]
    paginate_by = 20