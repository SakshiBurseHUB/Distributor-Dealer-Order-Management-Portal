from django.db import transaction

from apps.accounts.models import Role, User

from .models import Customer


@transaction.atomic
def register_distributor(data, created_by):
    """Create the inactive login and the distributor record together."""
    user = User.objects.create_user(
        email=data["email"],
        password=data["password1"],
        full_name=data["contact_person"],
        phone=data["phone"],
        role=Role.DISTRIBUTOR,
        is_active=False,  # activated after approval
    )
    fields = ("company_name", "gst_number", "address", "city", "state", "pincode")
    return Customer.objects.create(
        user=user,
        customer_type=Customer.Type.DISTRIBUTOR,
        created_by=created_by,
        **{name: data[name] for name in fields},
    )
