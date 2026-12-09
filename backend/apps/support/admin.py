from django.contrib import admin

from .models import Ticket, TicketMessage


class MessageInline(admin.StackedInline):
    model = TicketMessage
    extra = 0


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ["id", "subject", "client", "category", "status", "priority", "assigned_to", "updated_at"]
    list_filter = ["status", "priority", "category", "client"]
    search_fields = ["subject", "requester_email"]
    inlines = [MessageInline]
