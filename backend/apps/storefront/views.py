"""Public store API (no login). Mounted at /api/store/."""
import json
import logging

from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.products.models import Category

from . import paystack
from .models import Payment
from .services import CheckoutError, confirm_payment, create_order, quote, start_payment, store_listings

logger = logging.getLogger("bizzangu")


class PublicAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


def product_card(listing):
    p = listing.product
    return {
        "sku": p.sku, "name": listing.title or p.name, "price": str(listing.price), "currency": listing.currency,
        "category": p.category.name if p.category else None,
        "category_slug": p.category.slug if p.category else None,
        "image": (p.image_urls or [None])[0], "delivery_estimate": p.delivery_estimate, "is_demo": p.is_demo,
    }


class StoreConfigView(PublicAPIView):
    def get(self, request):
        return Response({
            "currency": settings.STORE_CURRENCY, "flat_shipping": settings.STORE_FLAT_SHIPPING,
            "free_shipping_over": settings.STORE_FREE_SHIPPING_OVER,
            "simulated_checkout": settings.STORE_SIMULATED_CHECKOUT,
            "payments_enabled": bool(settings.PAYSTACK_SECRET_KEY) or settings.STORE_SIMULATED_CHECKOUT,
        })


class CategoryListView(PublicAPIView):
    def get(self, request):
        cat_ids = store_listings().values_list("product__category", flat=True).distinct()
        cats = Category.objects.filter(pk__in=cat_ids).order_by("name")
        return Response([{"name": c.name, "slug": c.slug} for c in cats])


class ProductListView(PublicAPIView):
    def get(self, request):
        qs = store_listings()
        if cat := request.query_params.get("category"):
            qs = qs.filter(product__category__slug=cat)
        if term := request.query_params.get("q", "").strip()[:80]:
            qs = qs.filter(Q(product__name__icontains=term) | Q(product__description__icontains=term)
                           | Q(title__icontains=term))
        sort = request.query_params.get("sort")
        qs = qs.order_by({"price": "price", "-price": "-price", "new": "-product__created_at"}.get(sort, "product__name"))
        limit = min(int(request.query_params.get("limit", 60) or 60), 200)
        return Response([product_card(l) for l in qs[:limit]])


class ProductDetailView(PublicAPIView):
    def get(self, request, sku):
        listing = store_listings().filter(product__sku=sku).first()
        if listing is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        p = listing.product
        data = product_card(listing)
        data.update({"description": p.description, "specifications": p.specifications, "images": p.image_urls})
        related = store_listings().filter(product__category=p.category).exclude(pk=listing.pk)[:4]
        data["related"] = [product_card(l) for l in related]
        return Response(data)


class CartItemSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=40)
    quantity = serializers.IntegerField(min_value=1, max_value=20)


class QuoteView(PublicAPIView):
    def post(self, request):
        s = CartItemSerializer(data=request.data.get("items", []), many=True)
        s.is_valid(raise_exception=True)
        try:
            q = quote(s.validated_data)
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "lines": [{**product_card(l["listing"]), "quantity": l["quantity"], "line_total": str(l["line_total"])}
                      for l in q["lines"]],
            "subtotal": str(q["subtotal"]), "shipping": str(q["shipping"]), "total": str(q["total"]),
            "currency": q["currency"],
        })


class CheckoutSerializer(serializers.Serializer):
    items = CartItemSerializer(many=True)
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    phone = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    line1 = serializers.CharField(max_length=200)
    line2 = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    city = serializers.CharField(max_length=100)
    region = serializers.CharField(max_length=100, required=False, allow_blank=True, default="")
    postcode = serializers.CharField(max_length=20, required=False, allow_blank=True, default="")
    country = serializers.CharField(min_length=2, max_length=2)
    notes = serializers.CharField(max_length=1000, required=False, allow_blank=True, default="")
    accept_terms = serializers.BooleanField()

    def validate_accept_terms(self, v):
        if not v:
            raise serializers.ValidationError("Please accept the terms and returns policy.")
        return v

    def validate_country(self, v):
        return v.upper()


class CheckoutView(PublicAPIView):
    throttle_scope = "checkout"

    def get_throttles(self):
        from rest_framework.throttling import ScopedRateThrottle

        return [ScopedRateThrottle()]

    def post(self, request):
        if not (settings.PAYSTACK_SECRET_KEY or settings.STORE_SIMULATED_CHECKOUT):
            return Response({"detail": "Online payment is not available yet. Please contact us to order."},
                            status=status.HTTP_503_SERVICE_UNAVAILABLE)
        s = CheckoutSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = dict(s.validated_data)
        items = data.pop("items")
        try:
            order = create_order(items, data)
            result = start_payment(order)
        except (CheckoutError, paystack.PaystackError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"order_reference": order.reference, **result}, status=status.HTTP_201_CREATED)


def order_summary(order, payment=None):
    return {
        "reference": order.reference, "status": order.status, "status_label": order.get_status_display(),
        "placed_at": order.placed_at, "currency": order.currency, "subtotal": str(order.subtotal),
        "shipping": str(order.shipping_charged), "total": str(order.total),
        "items": [{"title": i.title, "quantity": i.quantity, "line_total": str(i.line_total)} for i in order.items.all()],
        "shipments": [{"carrier": s.carrier, "tracking_number": s.tracking_number, "tracking_url": s.tracking_url,
                       "status": s.get_status_display(), "shipped_at": s.shipped_at} for s in order.shipments.all()],
        "payment_status": payment.status if payment else None,
        "simulated": bool(payment and payment.provider == Payment.Provider.SIMULATED),
    }


class VerifyPaymentView(PublicAPIView):
    """Called by the checkout-complete page after Paystack redirects back."""

    def get(self, request):
        reference = request.query_params.get("reference") or request.query_params.get("trxref") or ""
        try:
            payment = confirm_payment(reference.strip())
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except paystack.PaystackError as exc:
            return Response({"detail": f"We could not confirm the payment yet: {exc}"}, status=status.HTTP_502_BAD_GATEWAY)
        return Response(order_summary(payment.order, payment))


class TrackOrderView(PublicAPIView):
    throttle_scope = "tracking"

    def get_throttles(self):
        from rest_framework.throttling import ScopedRateThrottle

        return [ScopedRateThrottle()]

    def post(self, request):
        reference = str(request.data.get("reference", "")).strip().upper()
        email = str(request.data.get("email", "")).strip().lower()
        order = Order.objects.filter(reference=reference, channel="bizzangu_store",
                                     customer__email__iexact=email).first() if reference and email else None
        if order is None:
            return Response({"detail": "No order matches that reference and email."}, status=status.HTTP_404_NOT_FOUND)
        return Response(order_summary(order))


@method_decorator(csrf_exempt, name="dispatch")
class PaystackWebhookView(View):
    def post(self, request):
        if not paystack.valid_signature(request.body, request.headers.get("x-paystack-signature", "")):
            return HttpResponse(status=401)
        try:
            event = json.loads(request.body)
        except ValueError:
            return HttpResponse(status=400)
        if event.get("event") == "charge.success":
            reference = (event.get("data") or {}).get("reference", "")
            try:
                confirm_payment(reference)  # re-verifies with Paystack; never trusts the payload alone
            except (CheckoutError, paystack.PaystackError):
                logger.warning("Paystack webhook for unknown/unverifiable reference %s", reference)
        return HttpResponse(status=200)
