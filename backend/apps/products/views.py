from django.contrib import messages
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import CreateView, ListView, UpdateView

from apps.accounts.models import Role
from apps.accounts.permissions import RoleRequiredMixin
from apps.core.models import AuditLog
from apps.core.services import log_action

from .forms import CategoryForm, ProductForm
from .models import Category, Product


class AdminOnlyMixin(RoleRequiredMixin):
    allowed_roles = (Role.COMPANY_ADMIN,)


class SaveAndLogMixin:
    """Save the record, then write an audit log entry."""

    action = None  # set by each subclass

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(self.action, user=self.request.user,
                   target=f"{self.model.__name__}: {self.object}", request=self.request)
        messages.success(self.request, "Saved successfully.")
        return response


class FormPageMixin(SaveAndLogMixin):
    template_name = "products/form.html"
    title = ""

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.title
        return context


class ProductListView(AdminOnlyMixin, ListView):
    model = Product
    template_name = "products/product_list.html"
    context_object_name = "products"
    paginate_by = 20

    def get_queryset(self):
        rows = Product.objects.select_related("category")
        query = self.request.GET.get("q", "").strip()
        if query:
            rows = rows.filter(Q(sku__icontains=query) | Q(name__icontains=query))
        return rows

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["query"] = self.request.GET.get("q", "").strip()
        return context


class ProductCreateView(AdminOnlyMixin, FormPageMixin, CreateView):
    model = Product
    form_class = ProductForm
    action = AuditLog.Action.CREATE
    title = "Add product"
    success_url = reverse_lazy("products:product_list")


class ProductUpdateView(AdminOnlyMixin, FormPageMixin, UpdateView):
    model = Product
    form_class = ProductForm
    action = AuditLog.Action.UPDATE
    title = "Edit product"
    success_url = reverse_lazy("products:product_list")


class CategoryListView(AdminOnlyMixin, ListView):
    model = Category
    template_name = "products/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return Category.objects.select_related("parent")


class CategoryCreateView(AdminOnlyMixin, FormPageMixin, CreateView):
    model = Category
    form_class = CategoryForm
    action = AuditLog.Action.CREATE
    title = "Add category"
    success_url = reverse_lazy("products:category_list")
