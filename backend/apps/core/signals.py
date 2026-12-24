from django.contrib.auth.signals import (
    user_logged_in,
    user_logged_out,
    user_login_failed,
)
from django.dispatch import receiver

from .models import AuditLog
from .services import log_action


@receiver(user_logged_in)
def record_login(sender, request, user, **kwargs):
    log_action(AuditLog.Action.LOGIN, user=user, request=request)


@receiver(user_logged_out)
def record_logout(sender, request, user, **kwargs):
    if user:
        log_action(AuditLog.Action.LOGOUT, user=user, request=request)


@receiver(user_login_failed)
def record_failed_login(sender, credentials, request=None, **kwargs):
    email = credentials.get("username") or ""
    log_action(AuditLog.Action.LOGIN_FAILED, email=email, request=request)