from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import StaffUserViewSet
from apps.clients.views import ClientViewSet
from apps.core.views import AuditLogViewSet
from apps.dashboard.views import DashboardView
from apps.enquiries.views import EnquiryViewSet, PublicEnquiryView
from apps.finance.views import ExpenseViewSet, FinanceSummaryView, InvoiceViewSet
from apps.sourcing.views import QuotationViewSet, SourcingRequestViewSet
from apps.support.views import StoreContactView, TicketViewSet
from apps.orders.views import CustomerViewSet, OrderViewSet, ShipmentViewSet
from apps.products.views import CategoryViewSet, ListingViewSet, ProductViewSet, SupplierOfferViewSet
from apps.suppliers.views import SupplierViewSet

router = DefaultRouter()
router.register("clients", ClientViewSet, basename="client")
router.register("users", StaffUserViewSet, basename="user")
router.register("suppliers", SupplierViewSet, basename="supplier")
router.register("categories", CategoryViewSet, basename="category")
router.register("products", ProductViewSet, basename="product")
router.register("supplier-offers", SupplierOfferViewSet, basename="supplier-offer")
router.register("listings", ListingViewSet, basename="listing")
router.register("customers", CustomerViewSet, basename="customer")
router.register("orders", OrderViewSet, basename="order")
router.register("shipments", ShipmentViewSet, basename="shipment")
router.register("audit-logs", AuditLogViewSet, basename="audit-log")
router.register("enquiries", EnquiryViewSet, basename="enquiry")
router.register("tickets", TicketViewSet, basename="ticket")
router.register("expenses", ExpenseViewSet, basename="expense")
router.register("invoices", InvoiceViewSet, basename="invoice")
router.register("sourcing-requests", SourcingRequestViewSet, basename="sourcing-request")
router.register("quotations", QuotationViewSet, basename="quotation")

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("finance/summary/", FinanceSummaryView.as_view(), name="finance-summary"),
    path("public/enquiries/", PublicEnquiryView.as_view(), name="public-enquiry"),
    path("public/store-contact/", StoreContactView.as_view(), name="public-store-contact"),
] + router.urls
