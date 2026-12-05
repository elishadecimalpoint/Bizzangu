from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.accounts.views import StaffUserViewSet
from apps.clients.views import ClientViewSet
from apps.core.views import AuditLogViewSet
from apps.dashboard.views import DashboardView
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

urlpatterns = [path("dashboard/", DashboardView.as_view(), name="dashboard")] + router.urls
