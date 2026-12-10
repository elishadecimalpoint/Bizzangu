"""Shopper accounts for the store (register, sign in, profile, order history,
password reset). Session-based on the store host; CSRF-protected."""
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import notifications
from apps.core.choices import SalesChannel
from apps.orders.models import Customer, Order

from .models import ShopperAccount
from .services import CheckoutError, store_client

SESSION_KEY = "shopper_id"
RESET_SALT = "bizzangu.shopper.reset"


def get_shopper(request):
    sid = request.session.get(SESSION_KEY)
    if not sid:
        return None
    return ShopperAccount.objects.select_related("customer").filter(pk=sid, is_active=True).first()


def _login(request, shopper):
    request.session.cycle_key()
    request.session[SESSION_KEY] = shopper.pk
    shopper.last_login = timezone.now()
    shopper.save(update_fields=["last_login"])


def shopper_payload(sh):
    c = sh.customer
    return {"email": sh.email, "name": sh.name, "phone": c.phone, "address": c.address or {},
            "marketing_opt_in": sh.marketing_opt_in, "since": sh.created_at}


@method_decorator(csrf_protect, name="dispatch")
class ShopperView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=200)
    email = serializers.EmailField()
    password = serializers.CharField(max_length=128)
    marketing_opt_in = serializers.BooleanField(default=False)


class RegisterView(ShopperView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_form"

    @transaction.atomic
    def post(self, request):
        s = RegisterSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        email = d["email"].strip().lower()
        if ShopperAccount.objects.filter(email__iexact=email).exists():
            return Response({"detail": "An account with this email already exists. Sign in instead."}, status=400)
        try:
            validate_password(d["password"])
        except DjangoValidationError as exc:
            return Response({"password": exc.messages}, status=400)
        try:
            client = store_client()
        except CheckoutError as exc:
            return Response({"detail": str(exc)}, status=503)
        # Re-use the customer record from earlier guest orders with the same email.
        customer = Customer.objects.filter(client=client, channel=SalesChannel.BIZZANGU_STORE, email__iexact=email,
                                           shopper_account__isnull=True).first()
        if customer is None:
            customer = Customer.objects.create(client=client, channel=SalesChannel.BIZZANGU_STORE, name=d["name"], email=email)
        sh = ShopperAccount(email=email, name=d["name"], customer=customer, marketing_opt_in=d["marketing_opt_in"])
        sh.set_password(d["password"])
        sh.save()
        _login(request, sh)
        return Response(shopper_payload(sh), status=status.HTTP_201_CREATED)


class LoginView(ShopperView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        from apps.accounts import security

        email = str(request.data.get("email", "")).strip().lower()
        if security.account_locked(f"shopper:{email}"):
            return Response({"detail": f"Too many failed attempts. Try again in {security.LOCKOUT_SECONDS // 60} minutes, "
                                       "or reset your password."}, status=429)
        sh = ShopperAccount.objects.select_related("customer").filter(email__iexact=email, is_active=True).first()
        if sh is None or not sh.check_password(str(request.data.get("password", ""))):
            security.record_failure(f"shopper:{email}")
            return Response({"detail": "Email or password is incorrect."}, status=400)
        security.clear_failures(f"shopper:{email}")
        _login(request, sh)
        return Response(shopper_payload(sh))


class LogoutView(ShopperView):
    def post(self, request):
        request.session.pop(SESSION_KEY, None)
        return Response(status=204)


class MeView(ShopperView):
    def get(self, request):
        sh = get_shopper(request)
        if sh is None:
            return Response({"detail": "Not signed in."}, status=401)
        return Response(shopper_payload(sh))

    def patch(self, request):
        sh = get_shopper(request)
        if sh is None:
            return Response({"detail": "Not signed in."}, status=401)
        c = sh.customer
        if "name" in request.data:
            sh.name = c.name = str(request.data["name"])[:200]
        if "marketing_opt_in" in request.data:
            sh.marketing_opt_in = bool(request.data["marketing_opt_in"])
        if "phone" in request.data:
            c.phone = str(request.data["phone"])[:40]
        if isinstance(request.data.get("address"), dict):
            a = request.data["address"]
            c.address = {k: str(a.get(k, ""))[:200] for k in ("line1", "line2", "city", "region", "postcode", "country")}
            c.country = c.address["country"].upper()[:2]
        sh.save()
        c.save()
        return Response(shopper_payload(sh))


class ChangePasswordView(ShopperView):
    def post(self, request):
        sh = get_shopper(request)
        if sh is None:
            return Response({"detail": "Not signed in."}, status=401)
        if not sh.check_password(str(request.data.get("old_password", ""))):
            return Response({"detail": "Current password is incorrect."}, status=400)
        try:
            validate_password(str(request.data.get("new_password", "")))
        except DjangoValidationError as exc:
            return Response({"new_password": exc.messages}, status=400)
        sh.set_password(request.data["new_password"])
        sh.save(update_fields=["password", "updated_at"])
        return Response({"ok": True})


class OrdersView(ShopperView):
    def get(self, request):
        sh = get_shopper(request)
        if sh is None:
            return Response({"detail": "Not signed in."}, status=401)
        orders = Order.objects.filter(customer=sh.customer, channel=SalesChannel.BIZZANGU_STORE) \
            .prefetch_related("items", "shipments").order_by("-placed_at")[:100]
        from .views import order_summary

        return Response([order_summary(o) for o in orders])


class PasswordResetRequestView(ShopperView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = str(request.data.get("email", "")).strip().lower()
        sh = ShopperAccount.objects.filter(email__iexact=email, is_active=True).first() if email else None
        if sh is not None:
            token = signing.TimestampSigner(salt=RESET_SALT).sign(f"{sh.pk}:{sh.password[-12:]}")
            link = f"{settings.STORE_URL.rstrip('/')}/account/reset?token={signing.b64_encode(token.encode()).decode()}"
            notifications.shopper_password_reset(sh, link)
        return Response({"ok": True, "message": "If that email has an account, a reset link is on its way."})


class PasswordResetConfirmView(ShopperView):
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        try:
            raw = signing.b64_decode(str(request.data.get("token", "")).encode()).decode()
            value = signing.TimestampSigner(salt=RESET_SALT).unsign(raw, max_age=60 * 60 * 24)
            pk, pw_tail = value.split(":", 1)
            sh = ShopperAccount.objects.get(pk=pk, is_active=True)
            if sh.password[-12:] != pw_tail:  # link stops working once the password changes
                raise ValueError
        except Exception:
            return Response({"detail": "This reset link is invalid or has expired."}, status=400)
        try:
            validate_password(str(request.data.get("password", "")))
        except DjangoValidationError as exc:
            return Response({"password": exc.messages}, status=400)
        sh.set_password(request.data["password"])
        sh.save(update_fields=["password", "updated_at"])
        _login(request, sh)
        return Response(shopper_payload(sh))
