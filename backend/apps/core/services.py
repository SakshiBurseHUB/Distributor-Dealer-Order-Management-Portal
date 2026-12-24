from .models import AuditLog


def log_action(action, user=None, target="", email="", request=None):
    """Save one entry in the audit log."""
    ip_address = request.META.get("REMOTE_ADDR") if request else None
    return AuditLog.objects.create(
        action=action,
        user=user,
        user_email=(user.email if user else email)[:254],
        target=target[:255],
        ip_address=ip_address or None,
    )