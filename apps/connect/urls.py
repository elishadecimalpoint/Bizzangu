from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (ConnectionViewSet, IntegrationErrorViewSet, OAuthCallbackView, PlatformListView,
                    StartConnectionView, WebhookView, WooCommerceKeysView)

router = DefaultRouter()
router.register("connections", ConnectionViewSet, basename="connection")
router.register("errors", IntegrationErrorViewSet, basename="integration-error")

urlpatterns = [
    path("platforms/", PlatformListView.as_view(), name="connect-platforms"),
    path("start/", StartConnectionView.as_view(), name="connect-start"),
    path("callback/<str:platform>/", OAuthCallbackView.as_view(), name="connect-callback"),
    path("woocommerce/keys/", WooCommerceKeysView.as_view(), name="connect-woo-keys"),
    path("webhooks/<str:platform>/", WebhookView.as_view(), name="connect-webhook"),
] + router.urls
