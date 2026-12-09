from django.contrib import admin

from .models import Enquiry


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ["created_at", "name", "email", "company", "service_interest", "status", "assigned_to"]
    list_filter = ["status", "service_interest"]
    search_fields = ["name", "email", "company", "message"]
