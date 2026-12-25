from django.contrib import messages
from django.db import IntegrityError
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import FormView, ListView

from apps.accounts.models import Role
from apps.accounts.permissions import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import log_action

from .forms import DistributorForm
from .models import Customer
from .services import register_distributor


class DistributorListView(RoleRequiredMixin, ListView):
    allowed_roles = (Role.COMPANY_ADMIN,)
    template_name = "network/distributor_list.html"
    context_object_name = "distributors"
    paginate_by = 20

    def get_queryset(self):
        rows = Customer.objects.filter(
            customer_type=Customer.Type.DISTRIBUTOR
        ).select_related("user")
        query = self.request.GET.get("q", "").strip()
        if query:
            rows = rows.filter(
                Q(code__icontains=query)
                | Q(company_name__icontains=query)
                | Q(gst_number__icontains=query)
            )
        return rows.order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        return context


class DistributorCreateView(RoleRequiredMixin, FormView):
    allowed_roles = (Role.COMPANY_ADMIN,)
    template_name = "network/distributor_form.html"
    form_class = DistributorForm
    success_url = reverse_lazy("network:distributor_list")

    def form_valid(self, form):
        try:
            customer = register_distributor(form.cleaned_data, self.request.user)
        except IntegrityError:
            form.add_error(None, "This email or GST number is already registered.")
            return self.form_invalid(form)
        log_action(AuditLog.Action.CREATE, user=self.request.user,
                   target=f"Customer: {customer}", request=self.request)
        messages.success(self.request,
                         f"{customer.code} registered. Waiting for approval.")
        return super().form_valid(form)
