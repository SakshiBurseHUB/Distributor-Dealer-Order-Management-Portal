from django.contrib import admin

from .models import AuditLog
from apps.core.models import AuditLog
from apps.core.services import log_action

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "user_email", "action", "target", "ip_address")
    list_filter = ("action",)
    search_fields = ("user_email", "target")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False