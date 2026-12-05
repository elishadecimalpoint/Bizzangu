from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class BizzanguUserAdmin(UserAdmin):
    list_display = ["username", "email", "role", "client", "is_active"]
    list_filter = ["role", "is_active", "client"]
    fieldsets = UserAdmin.fieldsets + (("Bizzangu", {"fields": ("role", "client", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Bizzangu", {"fields": ("email", "role", "client")}),)
