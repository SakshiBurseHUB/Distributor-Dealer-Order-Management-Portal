from django.core.exceptions import ValidationError
from django.db import transaction

from apps.accounts.models import Role, User

from .models import Customer, CustomerStatusHistory

Status = Customer.Status

# action name: (statuses it is allowed from, new status)
STATUS_ACTIONS = {
    "approve": ((Status.PENDING,), Status.APPROVED),
    "reject": ((Status.PENDING,), Status.REJECTED),
    "suspend": ((Status.APPROVED,), Status.SUSPENDED),
    "reactivate": ((Status.SUSPENDED,), Status.APPROVED),
    "deactivate": ((Status.APPROVED, Status.SUSPENDED), Status.DEACTIVATED),
}
REASON_REQUIRED = {"reject", "suspend", "deactivate"}


@transaction.atomic
def _register(data, created_by, role, customer_type, distributor=None):
    """Create the inactive login and the customer record together."""
    user = User.objects.create_user(
        email=data["email"],
        password=data["password1"],
        full_name=data["contact_person"],
        phone=data["phone"],
        role=role,
        is_active=False,  # activated after approval
    )
    fields = ("company_name", "gst_number", "address", "city", "state", "pincode")
    return Customer.objects.create(
        user=user,
        customer_type=customer_type,
        parent_distributor=distributor,
        created_by=created_by,
        **{name: data[name] for name in fields},
    )


def register_distributor(data, created_by):
    return _register(data, created_by, Role.DISTRIBUTOR, Customer.Type.DISTRIBUTOR)


def register_dealer(data, created_by, distributor):
    return _register(
        data, created_by, Role.DEALER, Customer.Type.DEALER, distributor
    )


def available_actions(customer):
    return [
        action for action, (allowed, _) in STATUS_ACTIONS.items()
        if customer.status in allowed
    ]


@transaction.atomic
def change_status(customer_id, action, changed_by, note=""):
    """Change the status, the login access and the history together."""
    # Lock the row, so two admins cannot change it at the same time
    customer = Customer.objects.select_for_update().get(pk=customer_id)
    if action not in available_actions(customer):
        raise ValidationError("This action is not allowed for the current status.")
    note = note.strip()[:255]
    if action in REASON_REQUIRED and not note:
        raise ValidationError("Please enter a reason.")

    old_status = customer.status
    customer.status = STATUS_ACTIONS[action][1]
    customer.save(update_fields=["status", "updated_at"])

    # Only an approved customer can log in
    customer.user.is_active = customer.status == Status.APPROVED
    customer.user.save(update_fields=["is_active"])

    CustomerStatusHistory.objects.create(
        customer=customer, old_status=old_status, new_status=customer.status,
        note=note, changed_by=changed_by,
    )
    return customer
