import json
import logging
from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponseRedirect, JsonResponse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.clients.models import Client
from apps.core.choices import SALES_PLATFORMS, Platform
from apps.core.permissions import CONNECTION_MANAGERS, RoleWritePermission
from apps.core.tenancy import accessible_client_ids, can_access_client

from . import services
from .adapters import REGISTRY, AdapterError, NotSupported, get_adapter_class
from .adapters.ebay import EbayAdapter
from .models import IntegrationError, MarketplaceConnection, SyncRun, WebhookEvent

logger = logging.getLogger("bizzangu")


# ------------------------------------------------------------------ serializers
class ConnectionSerializer(serializers.ModelSerializer):
    """Never exposes tokens or keys — only whether they exist."""

    platform_label = serializers.CharField(source="get_platform_display", read_only=True)
    has_credentials = serializers.SerializerMethodField()
    client_code = serializers.CharField(source="client.code", read_only=True)

    class Meta:
        model = MarketplaceConnection
        fields = ["id", "client", "client_code", "platform", "platform_label", "display_name", "status",
                  "external_account_id", "base_url", "marketplace_ids", "token_expires_at", "connected_by",
                  "connected_at", "last_synced_at", "last_error", "auto_sync", "is_demo", "has_credentials",
                  "is_supplier", "auto_order", "is_sandbox", "daily_spend_limit", "ship_from_country",
                  "preferred_logistic", "payment_method", "spent_today"]
        read_only_fields = [f for f in fields if f not in ("display_name", "auto_sync", "marketplace_ids", "auto_order",
                                                           "daily_spend_limit", "ship_from_country", "preferred_logistic",
                                                           "payment_method")]

    is_supplier = serializers.SerializerMethodField()
    spent_today = serializers.SerializerMethodField()

    def get_is_supplier(self, obj):
        return getattr(REGISTRY.get(obj.platform), "is_supplier", False)

    def get_spent_today(self, obj):
        if not self.get_is_supplier(obj):
            return None
        from apps.procurement.services import _spent_today

        return str(_spent_today(obj))

    def validate_daily_spend_limit(self, v):
        if v < 0:
            raise serializers.ValidationError("Must be zero or more.")
        return v

    def get_has_credentials(self, obj):
        return bool(obj.access_token or obj.api_key)


class SyncRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = SyncRun
        fields = ["id", "connection", "kind", "status", "triggered_by", "started_at", "finished_at",
                  "created_count", "updated_count", "skipped_count", "error_count", "message"]


class IntegrationErrorSerializer(serializers.ModelSerializer):
    class Meta:
        model = IntegrationError
        fields = ["id", "connection", "sync_run", "external_ref", "message", "payload", "resolved", "created_at"]
        read_only_fields = [f for f in fields if f != "resolved"]


class StartSerializer(serializers.Serializer):
    platform = serializers.ChoiceField(choices=Platform.choices)
    client = serializers.PrimaryKeyRelatedField(queryset=Client.objects.all(), required=False)
    store_url = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    api_key = serializers.CharField(max_length=300, required=False, allow_blank=True, default="", write_only=True)
    is_sandbox = serializers.BooleanField(required=False, default=False)


# ------------------------------------------------------------------ API views
class ConnectionViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                        viewsets.GenericViewSet):
    serializer_class = ConnectionSerializer
    permission_classes = [RoleWritePermission]
    write_roles = CONNECTION_MANAGERS
    filterset_fields = ["platform", "status", "client"]

    def get_queryset(self):
        return MarketplaceConnection.objects.filter(
            client_id__in=accessible_client_ids(self.request.user)).select_related("client")

    @action(detail=True, methods=["post"])
    def sync(self, request, pk=None):
        conn = self.get_object()
        if conn.status not in (MarketplaceConnection.Status.ACTIVE, MarketplaceConnection.Status.ERROR):
            return Response({"detail": "Reconnect this account before syncing."}, status=status.HTTP_409_CONFLICT)
        kind = request.data.get("kind", "orders")
        run = services.sync_listings(conn, request.user) if kind == "listings" else services.sync_orders(conn, request.user)
        return Response(SyncRunSerializer(run).data)

    @action(detail=True, methods=["post"])
    def disconnect(self, request, pk=None):
        conn = self.get_object()
        services.disconnect(conn, request.user)
        return Response(self.get_serializer(conn).data)

    @action(detail=True, methods=["post"], url_path="import-product")
    def import_product(self, request, pk=None):
        """Import a supplier product (CJ pid / BigBuy SKU) into the catalogue with its cost and variant IDs."""
        from decimal import Decimal, InvalidOperation

        conn = self.get_object()
        if not getattr(REGISTRY.get(conn.platform), "is_supplier", False):
            return Response({"detail": "Only supplier connections can import products."}, status=400)
        try:
            markup = Decimal(str(request.data.get("markup") or "2.5"))
        except InvalidOperation:
            return Response({"markup": "Enter a number, e.g. 2.5"}, status=400)
        if not (Decimal("1") <= markup <= Decimal("10")):
            return Response({"markup": "Use a markup between 1 and 10."}, status=400)
        try:
            products = services.import_supplier_product(conn, request.data.get("product_id", ""), markup=markup,
                                                        variant_refs=request.data.get("variant_refs") or None,
                                                        publish=bool(request.data.get("publish")), user=request.user)
        except AdapterError as exc:
            return Response({"detail": str(exc)}, status=400)
        return Response({"created": [{"id": p.id, "sku": p.sku, "name": p.name, "selling_price": str(p.selling_price or "")}
                                     for p in products]}, status=201)

    @action(detail=True, methods=["get"], url_path="sync-history")
    def sync_history(self, request, pk=None):
        runs = self.get_object().sync_runs.all()[:50]
        return Response(SyncRunSerializer(runs, many=True).data)


class IntegrationErrorViewSet(mixins.ListModelMixin, mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = IntegrationErrorSerializer
    permission_classes = [RoleWritePermission]
    write_roles = CONNECTION_MANAGERS
    filterset_fields = ["connection", "resolved"]

    def get_queryset(self):
        return IntegrationError.objects.filter(connection__client_id__in=accessible_client_ids(self.request.user))


class PlatformListView(APIView):
    """What the Connect screen shows: every platform and whether it can be connected now."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = []
        for key, adapter in REGISTRY.items():
            available = adapter.auth_type != "unavailable" and adapter.is_configured()
            rows.append({
                "platform": key, "label": adapter.label, "role": "sales" if key in SALES_PLATFORMS else "sourcing",
                "auto_order": getattr(adapter, "supports_auto_order", False),
                "available": available, "auth_type": adapter.auth_type,
                "reason": "" if available else (adapter.unavailable_reason or "App credentials not configured yet."),
                "supports": {"orders": adapter.supports_orders, "listings": adapter.supports_listings,
                             "tracking_push": adapter.supports_tracking_push},
            })
        return Response(rows)


class StartConnectionView(APIView):
    permission_classes = [RoleWritePermission]
    write_roles = CONNECTION_MANAGERS

    def post(self, request):
        s = StartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = request.user
        client = s.validated_data.get("client") or (user.client if user.client_id else None)
        if client is None or not can_access_client(user, client):
            return Response({"detail": "Choose a client you have access to."}, status=status.HTTP_403_FORBIDDEN)
        try:
            if REGISTRY[s.validated_data["platform"]].auth_type == "api_key":
                conn = services.connect_supplier(user=user, client=client, platform=s.validated_data["platform"],
                                                 api_key=s.validated_data["api_key"], is_sandbox=s.validated_data["is_sandbox"])
                return Response({"connection": ConnectionSerializer(conn).data}, status=status.HTTP_201_CREATED)
            url, conn = services.start_authorisation(user=user, client=client, platform=s.validated_data["platform"],
                                                     store_url=s.validated_data["store_url"])
        except (NotSupported, AdapterError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if conn is not None:
            return Response({"connection": ConnectionSerializer(conn).data}, status=status.HTTP_201_CREATED)
        return Response({"authorization_url": url})


def _frontend(result, platform, message=""):
    q = urlencode({"platform": platform, "result": result, **({"message": message} if message else {})})
    return HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL.rstrip('/')}/connect?{q}")


class OAuthCallbackView(View):
    """Browser lands here after approving (or declining) on the platform."""

    def get(self, request, platform):
        if not request.user.is_authenticated:
            return _frontend("error", platform, "Please sign in to Bizzangu and start the connection again.")
        if platform == "woocommerce":
            # Keys already arrived server-to-server; just confirm they did.
            st = services.OAuthState.objects.filter(state=request.GET.get("state", ""), platform=platform,
                                                    user=request.user).first()
            if st and st.extra.get("connection_id") and st.used_at is None:
                st.used_at = timezone.now()
                st.save(update_fields=["used_at"])
                return _frontend("success", platform)
            return _frontend("error", platform, "WooCommerce did not send API keys. Was access approved?")
        try:
            get_adapter_class(platform)
            services.complete_oauth(platform=platform, params=request.GET.dict(), user=request.user)
        except (AdapterError, NotSupported) as exc:
            logger.warning("OAuth callback failed for %s: %s", platform, exc)
            return _frontend("error", platform, str(exc))
        return _frontend("success", platform)


@method_decorator(csrf_exempt, name="dispatch")
class WooCommerceKeysView(View):
    """WooCommerce POSTs generated consumer keys here (no browser session)."""

    def post(self, request):
        try:
            payload = json.loads(request.body or b"{}")
            services.store_woocommerce_keys(payload)
        except (ValueError, AdapterError) as exc:
            logger.warning("Rejected WooCommerce key delivery: %s", exc)
            return JsonResponse({"ok": False}, status=400)
        return JsonResponse({"ok": True})


@method_decorator(csrf_exempt, name="dispatch")
class WebhookView(View):
    """Inbound notifications. Unverified events are stored but never processed."""

    def get(self, request, platform):
        # eBay Marketplace Account Deletion endpoint validation.
        if platform == "ebay" and "challenge_code" in request.GET:
            endpoint = f"{settings.PLATFORM_BASE_URL.rstrip('/')}/api/connect/webhooks/ebay/"
            return JsonResponse({"challengeResponse": EbayAdapter.challenge_response(request.GET["challenge_code"], endpoint)})
        return JsonResponse({"detail": "Method not allowed"}, status=405)

    def post(self, request, platform):
        try:
            payload = json.loads(request.body or b"{}")
        except ValueError:
            return JsonResponse({"ok": False}, status=400)
        conn = None
        if platform == "woocommerce":
            source = request.headers.get("X-WC-Webhook-Source", "").rstrip("/")
            conn = MarketplaceConnection.objects.filter(platform=platform, base_url__startswith=source).first() if source else None
            event_id = request.headers.get("X-WC-Webhook-Delivery-ID", "")
            topic = request.headers.get("X-WC-Webhook-Topic", "")
        elif platform == "ebay":
            meta = payload.get("metadata", {})
            event_id = (payload.get("notification") or {}).get("notificationId", "")
            topic = meta.get("topic", "")
        elif platform == "shopify":
            shop = request.headers.get("X-Shopify-Shop-Domain", "")
            conn = MarketplaceConnection.objects.filter(platform=platform, external_account_id=shop).first()
            event_id = request.headers.get("X-Shopify-Webhook-Id", "")
            topic = request.headers.get("X-Shopify-Topic", "")
        else:
            return JsonResponse({"ok": False}, status=404)
        if not event_id:
            return JsonResponse({"ok": False}, status=400)
        valid = get_adapter_class(platform).verify_webhook(request, conn)
        if platform == "shopify" and not valid:
            return JsonResponse({"ok": False}, status=401)
        if not valid:
            # Unsigned notifications are kept for review but never acted on, and are rate limited
            # so nobody can fill the database with fake events.
            from apps.accounts import security
            if security.rate_limited(f"webhook-unverified:{security.client_ip(request)}", 30, 3600):
                return JsonResponse({"ok": False}, status=429)
        event, created = WebhookEvent.objects.get_or_create(
            platform=platform, event_id=event_id,
            defaults={"connection": conn, "topic": topic, "signature_valid": valid, "payload": payload})
        if not created:
            return JsonResponse({"ok": True, "duplicate": True})
        if valid:
            self.handle_privacy(platform, topic, payload, conn, event)
        return JsonResponse({"ok": True}, status=200 if valid or platform == "ebay" else 401)

    @staticmethod
    def handle_privacy(platform, topic, payload, conn, event):
        """Marketplace privacy obligations: erase personal data on request."""
        from apps.orders.models import Customer

        try:
            if platform == "ebay" and topic == "MARKETPLACE_ACCOUNT_DELETION":
                data = (payload.get("notification") or {}).get("data", {})
                services.redact_customers(platform="ebay", external_ids=[data.get("username"), data.get("userId")])
            elif platform == "shopify" and topic == "customers/redact":
                cust = payload.get("customer") or {}
                services.redact_customers(platform="shopify", connection=conn,
                                          external_ids=[str(cust.get("id") or "")], emails=[cust.get("email")])
            elif platform == "shopify" and topic == "shop/redact" and conn is not None:
                ids = Customer.objects.filter(client=conn.client, channel="shopify") \
                    .values_list("external_customer_id", flat=True)
                services.redact_customers(platform="shopify", connection=conn, external_ids=list(ids))
                services.disconnect(conn, None)
            else:
                return
            event.processed_at = timezone.now()
            event.save(update_fields=["processed_at"])
        except Exception as exc:  # pragma: no cover
            logger.exception("Privacy webhook handling failed")
            event.error = str(exc)[:1000]
            event.save(update_fields=["error"])
