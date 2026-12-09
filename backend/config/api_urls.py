from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import StaffUserViewSet
from apps.clients.views import ClientViewSet
from apps.core.views import AuditLogViewSet
from apps.cms.views import BlogPostViewSet, PublicBlogView, PublicTestimonialsView, TestimonialViewSet
from apps.dashboard.exports import ExportView
from apps.dashboard.views import ChartsView, DashboardView
from apps.enquiries.views import EnquiryViewSet, PublicEnquiryView
from apps.finance.views import ExpenseViewSet, FinanceSummaryView, InvoiceViewSet, PublicInvoiceView
from apps.storefront.manage_api import (DiscountViewSet, ProductImageViewSet, ReviewModerationViewSet,
                                       ShippingZoneViewSet, TaxRateViewSet)
from apps.procurement.views import PurchaseOrderViewSet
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
router.register("discounts", DiscountViewSet, basename="discount")
router.register("shipping-zones", ShippingZoneViewSet, basename="shipping-zone")
router.register("tax-rates", TaxRateViewSet, basename="tax-rate")
router.register("reviews", ReviewModerationViewSet, basename="review")
router.register("product-images", ProductImageViewSet, basename="product-image")
router.register("blog-posts", BlogPostViewSet, basename="blog-post")
router.register("purchase-orders", PurchaseOrderViewSet, basename="purchase-order")
router.register("testimonials", TestimonialViewSet, basename="testimonial")

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("finance/summary/", FinanceSummaryView.as_view(), name="finance-summary"),
    path("dashboard/charts/", ChartsView.as_view(), name="dashboard-charts"),
    path("exports/<str:kind>/", ExportView.as_view(), name="export"),
    path("public/blog/", PublicBlogView.as_view(), name="public-blog"),
    path("public/blog/<slug:slug>/", PublicBlogView.as_view(), name="public-blog-post"),
    path("public/testimonials/", PublicTestimonialsView.as_view(), name="public-testimonials"),
    path("public/invoices/<str:token>/", PublicInvoiceView.as_view(), name="public-invoice"),
    path("public/invoices/<str:token>/<str:mode>/", PublicInvoiceView.as_view(), name="public-invoice-action"),
    path("public/enquiries/", PublicEnquiryView.as_view(), name="public-enquiry"),
    path("public/store-contact/", StoreContactView.as_view(), name="public-store-contact"),
] + router.urls
