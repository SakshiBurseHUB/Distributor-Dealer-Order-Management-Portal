from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import DetailView, FormView, ListView

from apps.accounts.models import Role
from apps.accounts.permissions import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import log_action

from .forms import DealerForm, DistributorForm
from .models import Customer
from .services import (
    available_actions,
    change_status,
    register_dealer,
    register_distributor,
)


def distributors():
    return Customer.objects.filter(
        customer_type=Customer.Type.DISTRIBUTOR
    ).select_related("user")


def dealers_for(user):
    """Company admins see all dealers. A distributor sees only their own."""
    rows = Customer.objects.filter(
        customer_type=Customer.Type.DEALER
    ).select_related("user", "parent_distributor")
    if user.has_role(Role.COMPANY_ADMIN):
        return rows
    return rows.filter(parent_distributor__user=user)


class CompanyAdminMixin(RoleRequiredMixin):
    allowed_roles = (Role.COMPANY_ADMIN,)


class DealerViewerMixin(RoleRequiredMixin):
    allowed_roles = (Role.COMPANY_ADMIN, Role.DISTRIBUTOR)


class ApprovedDistributorMixin(RoleRequiredMixin):
    def test_func(self):
        user = self.request.user
        self.distributor = distributors().filter(
            user=user, status=Customer.Status.APPROVED
        ).first()
        return user.role == Role.DISTRIBUTOR and self.distributor is not None


class SearchListMixin:
    """Search by ID, company or GST number."""

    paginate_by = 20

    def search(self, rows):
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


class DistributorListView(CompanyAdminMixin, SearchListMixin, ListView):
    template_name = "network/distributor_list.html"
    context_object_name = "distributors"

    def get_queryset(self):
        return self.search(distributors())


class DealerListView(DealerViewerMixin, SearchListMixin, ListView):
    template_name = "network/dealer_list.html"
    context_object_name = "dealers"

    def get_queryset(self):
        return self.search(dealers_for(self.request.user))


class RegistrationView(FormView):
    """Saving steps shared by the distributor and dealer forms."""

    def register(self, data):
        raise NotImplementedError

    def form_valid(self, form):
        try:
            customer = self.register(form.cleaned_data)
        except IntegrityError:
            form.add_error(None, "This email or GST number is already registered.")
            return self.form_invalid(form)
        log_action(AuditLog.Action.CREATE, user=self.request.user,
                   target=f"Customer: {customer}", request=self.request)
        messages.success(self.request,
                         f"{customer.code} registered. Waiting for approval.")
        return super().form_valid(form)


class DistributorCreateView(CompanyAdminMixin, RegistrationView):
    template_name = "network/distributor_form.html"
    form_class = DistributorForm
    success_url = reverse_lazy("network:distributor_list")

    def register(self, data):
        return register_distributor(data, self.request.user)


class DealerCreateView(ApprovedDistributorMixin, RegistrationView):
    template_name = "network/dealer_form.html"
    form_class = DealerForm
    success_url = reverse_lazy("network:dealer_list")

    def register(self, data):
        return register_dealer(data, self.request.user, self.distributor)


class CustomerDetailView(DetailView):
    template_name = "network/customer_detail.html"
    context_object_name = "customer"
    list_name = ""
    status_name = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        is_admin = self.request.user.has_role(Role.COMPANY_ADMIN)
        context["actions"] = available_actions(self.object) if is_admin else []
        context["history"] = self.object.history.select_related("changed_by")
        context["list_url"] = reverse(self.list_name)
        context["status_url"] = reverse(self.status_name, args=[self.object.pk])
        return context


class DistributorDetailView(CompanyAdminMixin, CustomerDetailView):
    list_name = "network:distributor_list"
    status_name = "network:distributor_status"

    def get_queryset(self):
        return distributors()


class DealerDetailView(DealerViewerMixin, CustomerDetailView):
    list_name = "network:dealer_list"
    status_name = "network:dealer_status"

    def get_queryset(self):
        return dealers_for(self.request.user)


class StatusView(CompanyAdminMixin, View):
    http_method_names = ["post"]  # status can change only through a form
    detail_name = ""

    def get_queryset(self):
        raise NotImplementedError

    def post(self, request, pk):
        customer = get_object_or_404(self.get_queryset(), pk=pk)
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
        return redirect(self.detail_name, pk=pk)


class DistributorStatusView(StatusView):
    detail_name = "network:distributor_detail"

    def get_queryset(self):
        return distributors()


class DealerStatusView(StatusView):
    detail_name = "network:dealer_detail"

    def get_queryset(self):
        return dealers_for(self.request.user)
