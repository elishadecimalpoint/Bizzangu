"""Public store API (no login). Mounted at /api/store/."""
import json
import logging

from django.conf import settings
from django.db.models import Q
from django.http import HttpResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt, csrf_protect
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order
from apps.products.models import Category

from . import paystack
from .models import Payment
from django.db.models import Avg, Count

from .accounts import get_shopper
from .models import Review, ShippingZone
from .services import CheckoutError, confirm_payment, create_order, quote, start_payment
from .services import store_listings as _store_listings


def store_listings():
    approved = Q(product__reviews__status="approved")
    return _store_listings().prefetch_related("product__images").annotate(
        avg_rating=Avg("product__reviews__rating", filter=approved),
        review_count=Count("product__reviews", filter=approved, distinct=True))

logger = logging.getLogger("bizzangu")


class PublicAPIView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


def product_card(listing):
    p = listing.product
    images = p.all_image_urls
    rating = getattr(listing, "avg_rating", None)
    return {
        "rating": round(float(rating), 1) if rating else None, "review_count": getattr(listing, "review_count", 0) or 0,
        "in_stock": (listing.quantity > 0) if listing.track_stock else True,
        "stock_left": listing.quantity if listing.track_stock and 0 < listing.quantity <= 5 else None,
        "compare_at_price": None,
        "sku": p.sku, "name": listing.title or p.name, "price": str(listing.price), "currency": listing.currency,
        "category": p.category.name if p.category else None,
        "category_slug": p.category.slug if p.category else None,
        "image": (images or [None])[0], "delivery_estimate": p.delivery_estimate, "is_demo": p.is_demo,
    }


class StoreConfigView(PublicAPIView):
    def get(self, request):
        from .services import store_client

        try:
            zones = ShippingZone.objects.filter(client=store_client(), is_active=True)
        except CheckoutError:
            zones = []
        return Response({
            "shipping_zones": [{"name": z.name, "countries": z.countries, "rate": str(z.rate),
                                "free_over": str(z.free_over) if z.free_over is not None else None,
                                "delivery_estimate": z.delivery_estimate} for z in zones],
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
        data.update({"description": p.description, "specifications": p.specifications, "images": p.all_image_urls})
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
            q = quote(s.validated_data, str(request.data.get("country", ""))[:2],
                      str(request.data.get("discount_code", ""))[:40], str(request.data.get("email", ""))[:200])
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "lines": [{**product_card(l["listing"]), "quantity": l["quantity"], "line_total": str(l["line_total"])}
                      for l in q["lines"]],
            "subtotal": str(q["subtotal"]), "discount": str(q["discount"]), "discount_code": q["discount_code"],
            "discount_error": q["discount_error"], "shipping": str(q["shipping"]), "tax": str(q["tax"]),
            "tax_label": q["tax_label"], "total": str(q["total"]), "currency": q["currency"],
            "delivery_estimate": q["delivery_estimate"], "shipping_zone": q["shipping_zone"],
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
    discount_code = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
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
            order = create_order(items, data, shopper=get_shopper(request))
            result = start_payment(order)
        except (CheckoutError, paystack.PaystackError) as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"order_reference": order.reference, **result}, status=status.HTTP_201_CREATED)


def order_summary(order, payment=None):
    return {
        "reference": order.reference, "status": order.status, "status_label": order.get_status_display(),
        "placed_at": order.placed_at, "currency": order.currency, "subtotal": str(order.subtotal),
        "shipping": str(order.shipping_charged), "tax": str(order.tax), "discount": str(order.discount_amount),
        "discount_code": order.discount_code, "total": str(order.total),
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
                if reference.startswith("INV-"):
                    from apps.finance.views import confirm_invoice_payment

                    confirm_invoice_payment(reference)
                else:
                    confirm_payment(reference)  # re-verifies with Paystack; never trusts the payload alone
            except (CheckoutError, paystack.PaystackError):
                logger.warning("Paystack webhook for unknown/unverifiable reference %s", reference)
        return HttpResponse(status=200)


class ReviewSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    title = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")
    body = serializers.CharField(min_length=10, max_length=3000)


@method_decorator(csrf_protect, name="post")
class ProductReviewsView(PublicAPIView):
    def get(self, request, sku):
        reviews = Review.objects.filter(product__sku=sku, product__client__code=settings.STORE_CLIENT_CODE,
                                        status=Review.Status.APPROVED).select_related("shopper")[:50]
        sh = get_shopper(request)
        can_review = False
        if sh is not None:
            can_review = Order.objects.filter(customer=sh.customer, items__product__sku=sku,
                                              status__in=["paid", "processing", "supplier_confirmed", "shipped", "in_transit", "delivered"]).exists() \
                and not Review.objects.filter(product__sku=sku, shopper=sh).exists()
        return Response({"can_review": can_review, "signed_in": sh is not None, "reviews": [
            {"rating": r.rating, "title": r.title, "body": r.body, "author": r.shopper.name.split(" ")[0],
             "created_at": r.created_at, "reply": r.reply, "verified": True} for r in reviews]})

    def post(self, request, sku):
        sh = get_shopper(request)
        if sh is None:
            return Response({"detail": "Sign in to write a review."}, status=401)
        order = Order.objects.filter(customer=sh.customer, items__product__sku=sku,
                                     status__in=["paid", "processing", "supplier_confirmed", "shipped", "in_transit", "delivered"]).first()
        if order is None:
            return Response({"detail": "Only customers who bought this product can review it."}, status=403)
        product = order.items.filter(product__sku=sku).first().product
        if Review.objects.filter(product=product, shopper=sh).exists():
            return Response({"detail": "You've already reviewed this product."}, status=400)
        s = ReviewSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        Review.objects.create(product=product, shopper=sh, order=order, **s.validated_data)
        return Response({"ok": True, "message": "Thanks! Your review will appear once it's approved."}, status=201)
