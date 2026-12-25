from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import DetailView, FormView, ListView

from apps.accounts.models import Role
from apps.accounts.permissions import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import log_action

from .forms import DistributorForm
from .models import Customer
from .services import available_actions, change_status, register_distributor


def distributors():
    return Customer.objects.filter(
        customer_type=Customer.Type.DISTRIBUTOR
    ).select_related("user")


class CompanyAdminMixin(RoleRequiredMixin):
    allowed_roles = (Role.COMPANY_ADMIN,)


class DistributorListView(CompanyAdminMixin, ListView):
    template_name = "network/distributor_list.html"
    context_object_name = "distributors"
    paginate_by = 20

    def get_queryset(self):
        rows = distributors()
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


class DistributorCreateView(CompanyAdminMixin, FormView):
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


class DistributorDetailView(CompanyAdminMixin, DetailView):
    template_name = "network/distributor_detail.html"
    context_object_name = "distributor"

    def get_queryset(self):
        return distributors()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["actions"] = available_actions(self.object)
        context["history"] = self.object.history.select_related("changed_by")
        return context


class DistributorStatusView(CompanyAdminMixin, View):
    http_method_names = ["post"]  # status can change only through a form

    def post(self, request, pk):
        customer = get_object_or_404(distributors(), pk=pk)
        try:
            customer = change_status(
                customer.pk, request.POST.get("action", ""),
                request.user, request.POST.get("note", ""),
            )
        except ValidationError as error:
            messages.error(request, error.messages[0])
        else:
            log_action(AuditLog.Action.UPDATE, user=request.user,
                       target=f"Customer: {customer} is {customer.status}",
                       request=request)
            messages.success(
                request, f"{customer.code} is now {customer.get_status_display()}."
            )
        return redirect("network:distributor_detail", pk=pk)
