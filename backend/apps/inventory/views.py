from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DetailView, ListView

from apps.accounts.models import Role
from apps.accounts.permissions import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import log_action

from .forms import StockRowForm, WarehouseForm
from .models import Stock, Warehouse


class AdminOnlyMixin(RoleRequiredMixin):
    allowed_roles = (Role.COMPANY_ADMIN,)


class WarehouseListView(AdminOnlyMixin, ListView):
    model = Warehouse
    template_name = "inventory/warehouse_list.html"
    context_object_name = "warehouses"


class WarehouseCreateView(AdminOnlyMixin, CreateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = "inventory/form.html"
    success_url = reverse_lazy("inventory:warehouse_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(AuditLog.Action.CREATE, user=self.request.user,
                   target=f"Warehouse: {self.object}", request=self.request)
        messages.success(self.request, "Warehouse saved.")
        return response


class WarehouseDetailView(AdminOnlyMixin, DetailView):
    model = Warehouse
    template_name = "inventory/warehouse_detail.html"
    context_object_name = "warehouse"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["stock_items"] = self.object.stock_items.select_related("product")
        context["stock_form"] = StockRowForm(warehouse=self.object)
        return context


@login_required
@require_POST
def add_stock_row(request, pk):
    if not request.user.has_role(Role.COMPANY_ADMIN):
        raise PermissionDenied
    warehouse = get_object_or_404(Warehouse, pk=pk)
    form = StockRowForm(request.POST, warehouse=warehouse)
    if form.is_valid():
        stock = Stock.objects.create(
            warehouse=warehouse, product=form.cleaned_data["product"],
            reorder_level=form.cleaned_data["reorder_level"],
        )
        log_action(AuditLog.Action.CREATE, user=request.user,
                   target=f"Stock row: {stock}", request=request)
        messages.success(request, "Product added to the warehouse.")
    else:
        for errors in form.errors.values():
            for error in errors:
                messages.error(request, error)
    return redirect("inventory:warehouse_detail", pk=warehouse.pk)
