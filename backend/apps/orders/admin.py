from django.contrib import admin

from .models import Order, OrderItem, OrderStatusHistory


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ("old_status", "new_status", "note", "changed_by", "changed_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "customer", "status", "grand_total", "created_at")
    list_filter = ("status",)
    search_fields = ("order_number", "customer__company_name")
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    readonly_fields = ("order_number", "created_at", "updated_at")
