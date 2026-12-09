from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.crypto import EncryptedTextField


class Role(models.TextChoices):
    # Bizzangu staff roles (section 6.5 of the blueprint)
    ADMIN = "admin", "Administrator"
    STORE_MANAGER = "store_manager", "E-commerce store manager"
    PRODUCT_RESEARCHER = "product_researcher", "Product researcher"
    SUPPLIER_COORDINATOR = "supplier_coordinator", "Supplier coordinator"
    ORDER_OFFICER = "order_officer", "Order-processing officer"
    SUPPORT_AGENT = "support_agent", "Customer support agent"
    DATA_ANALYST = "data_analyst", "Data analyst"
    DEVELOPER = "developer", "Developer"
    MARKETING = "marketing", "Marketing specialist"
    # External client roles
    CLIENT_OWNER = "client_owner", "Client owner"
    CLIENT_STAFF = "client_staff", "Client staff"


STAFF_ROLES = {
    Role.ADMIN, Role.STORE_MANAGER, Role.PRODUCT_RESEARCHER, Role.SUPPLIER_COORDINATOR,
    Role.ORDER_OFFICER, Role.SUPPORT_AGENT, Role.DATA_ANALYST, Role.DEVELOPER, Role.MARKETING,
}
CLIENT_ROLES = {Role.CLIENT_OWNER, Role.CLIENT_STAFF}


class User(AbstractUser):
    """A Bizzangu staff member or a user belonging to one client business."""

    email = models.EmailField(unique=True)
    role = models.CharField(max_length=32, choices=Role.choices, default=Role.CLIENT_STAFF)
    client = models.ForeignKey(
        "clients.Client", null=True, blank=True, on_delete=models.PROTECT, related_name="users",
        help_text="Required for client users; must be empty for Bizzangu staff.",
    )
    phone = models.CharField(max_length=32, blank=True)
    # Two-factor authentication (TOTP, e.g. Google Authenticator / Authy / Microsoft Authenticator)
    totp_secret = EncryptedTextField(blank=True, default="")
    totp_enabled = models.BooleanField(default=False)
    recovery_codes = models.JSONField(default=list, blank=True, help_text="Hashed single-use recovery codes")

    def clean(self):
        super().clean()
        if self.is_superuser:
            return
        if self.role in CLIENT_ROLES and not self.client_id:
            raise ValidationError({"client": "Client users must belong to a client."})
        if self.role in STAFF_ROLES and self.client_id:
            raise ValidationError({"client": "Bizzangu staff must not be attached to a client."})

    @property
    def is_bizzangu_staff(self):
        return self.is_superuser or self.role in STAFF_ROLES

    @property
    def is_platform_admin(self):
        return self.is_superuser or self.role == Role.ADMIN

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"
