from django.contrib import admin

from .models import Expense, Invoice, InvoiceLine


class LineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ["number", "client", "issue_date", "due_date", "currency", "status"]
    list_filter = ["status", "client"]
    inlines = [LineInline]


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["date", "client", "category", "description", "amount", "currency"]
    list_filter = ["category", "client"]
