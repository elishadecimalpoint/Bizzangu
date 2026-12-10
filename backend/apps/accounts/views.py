import time

from django.conf import settings
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import audit, notifications
from apps.core.permissions import RoleWritePermission
from apps.core.tenancy import accessible_client_ids
from apps.core.viewsets import AuditedModelViewSet

from . import security

from . import twofactor
from .models import CLIENT_ROLES, Role, User


class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    is_bizzangu_staff = serializers.BooleanField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name", "phone", "role", "client",
                  "is_active", "is_bizzangu_staff", "password", "last_login"]
        read_only_fields = ["last_login"]

    def validate(self, attrs):
        request = self.context["request"]
        actor = request.user
        role = attrs.get("role", getattr(self.instance, "role", None))
        client = attrs.get("client", getattr(self.instance, "client", None))
        if client is None and not actor.is_platform_admin and actor.client_id:
            client = attrs["client"] = actor.client
        pw = attrs.get("password")
        if pw:
            from django.contrib.auth.password_validation import validate_password
            try:
                validate_password(pw)
            except Exception as exc:
                raise serializers.ValidationError({"password": list(getattr(exc, "messages", [str(exc)]))})
        if role in CLIENT_ROLES and client is None:
            raise serializers.ValidationError({"client": "Client users must belong to a client."})
        if role not in CLIENT_ROLES and client is not None:
            raise serializers.ValidationError({"client": "Bizzangu staff must not be attached to a client."})
        if not actor.is_platform_admin:
            # Client owners may only manage client_staff users of their own business.
            if role != Role.CLIENT_STAFF or client is None or client.pk != actor.client_id:
                raise serializers.ValidationError("You may only manage staff accounts for your own business.")
        return attrs

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save()
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for k, v in validated_data.items():
            setattr(instance, k, v)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class StaffUserViewSet(AuditedModelViewSet):
    """Platform admins manage all users; client owners manage their own staff."""

    serializer_class = UserSerializer
    permission_classes = [RoleWritePermission]
    write_roles = {Role.CLIENT_OWNER}
    read_roles = {Role.CLIENT_OWNER}
    filterset_fields = ["role", "client", "is_active"]
    search_fields = ["username", "email", "first_name", "last_name"]

    def get_queryset(self):
        user = self.request.user
        qs = User.objects.all().order_by("username")
        if user.is_platform_admin:
            return qs
        return qs.filter(client_id__in=accessible_client_ids(user), client_id=user.client_id)



class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Call once from the frontend to receive the CSRF cookie."""

    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        s = LoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        username = s.validated_data["username"]
        if security.account_locked(username):
            audit.record("auth.login_locked", summary=f"username={username} ip={security.client_ip(request)}")
            return Response({"detail": f"Too many failed attempts for this account. Try again in {security.LOCKOUT_SECONDS // 60} minutes."},
                            status=status.HTTP_429_TOO_MANY_REQUESTS)
        user = authenticate(request, **s.validated_data)
        if user is None or not user.is_active:
            security.record_failure(username)
            audit.record("auth.login_failed", summary=f"username={username} ip={security.client_ip(request)}")
            return Response({"detail": "Invalid username or password."}, status=status.HTTP_400_BAD_REQUEST)
        if user.totp_enabled:
            request.session.cycle_key()
            request.session["pending_2fa_user"] = user.pk
            request.session["pending_2fa_at"] = int(time.time())
            request.session["pending_2fa_failures"] = 0
            return Response({"two_factor_required": True})
        security.clear_failures(username)
        login(request, user)
        request.session.set_expiry(settings.STAFF_SESSION_HOURS * 3600)
        audit.record("auth.login", user, actor=user, client=user.client)
        return Response(UserSerializer(user, context={"request": request}).data)


class LoginVerifyView(APIView):
    """Second step: a 6-digit authenticator code or a recovery code."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        uid = request.session.get("pending_2fa_user")
        started = request.session.get("pending_2fa_at", 0)
        if not uid or time.time() - started > 300:
            return Response({"detail": "Your sign-in expired. Please enter your password again."}, status=400)
        user = User.objects.filter(pk=uid, is_active=True).first()
        code = str(request.data.get("code", ""))
        if user is None or not (twofactor.verify_code(user.totp_secret, code, user_id=user.pk) or twofactor.use_recovery_code(user, code)):
            audit.record("auth.2fa_failed", user, actor=user)
            failures = request.session.get("pending_2fa_failures", 0) + 1
            if user is not None:
                security.record_failure(user.username)
            if failures >= 5:
                for k in ("pending_2fa_user", "pending_2fa_at", "pending_2fa_failures"):
                    request.session.pop(k, None)
                return Response({"detail": "Too many wrong codes. Please sign in again."}, status=400)
            request.session["pending_2fa_failures"] = failures
            return Response({"detail": "That code is not valid. Try the latest code from your app."}, status=400)
        security.clear_failures(user.username)
        login(request, user)
        request.session.set_expiry(settings.STAFF_SESSION_HOURS * 3600)
        request.session.pop("pending_2fa_failures", None)
        request.session["2fa_ok"] = True
        request.session.pop("pending_2fa_user", None)
        audit.record("auth.login", user, actor=user, client=user.client, summary="with two-factor")
        return Response(UserSerializer(user, context={"request": request}).data)


class TwoFactorSetupView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.totp_enabled:
            return Response({"detail": "Two-factor is already on."}, status=400)
        user.totp_secret = twofactor.new_secret()
        user.save(update_fields=["totp_secret"])
        uri = twofactor.provisioning_uri(user, user.totp_secret)
        return Response({"secret": user.totp_secret, "otpauth_uri": uri, "qr": twofactor.qr_svg_data_uri(uri)})


class TwoFactorEnableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not twofactor.verify_code(user.totp_secret, str(request.data.get("code", ""))):
            return Response({"detail": "That code is not valid. Check your phone's time is correct."}, status=400)
        codes, hashes = twofactor.make_recovery_codes()
        user.totp_enabled = True
        user.recovery_codes = hashes
        user.save(update_fields=["totp_enabled", "recovery_codes"])
        request.session["2fa_ok"] = True
        audit.record("auth.2fa_enabled", user)
        return Response({"enabled": True, "recovery_codes": codes})


class TwoFactorDisableView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.check_password(str(request.data.get("password", ""))):
            return Response({"detail": "Password is incorrect."}, status=400)
        if not twofactor.verify_code(user.totp_secret, str(request.data.get("code", ""))):
            return Response({"detail": "Authenticator code is not valid."}, status=400)
        user.totp_enabled, user.totp_secret, user.recovery_codes = False, "", []
        user.save(update_fields=["totp_enabled", "totp_secret", "recovery_codes"])
        audit.record("auth.2fa_disabled", user)
        return Response({"enabled": False})


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if not user.check_password(str(request.data.get("old_password", ""))):
            return Response({"detail": "Current password is incorrect."}, status=400)
        new = str(request.data.get("new_password", ""))
        try:
            validate_password(new, user)
        except DjangoValidationError as exc:
            return Response({"new_password": exc.messages}, status=400)
        user.set_password(new)
        user.save()
        update_session_auth_hash(request, user)
        audit.record("auth.password_changed", user)
        return Response({"ok": True})


class PasswordResetRequestView(APIView):
    """Always answers the same way, so it can't be used to discover accounts."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        user = User.objects.filter(email__iexact=email, is_active=True).first() if email else None
        if user is not None and user.has_usable_password():
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            link = f"{settings.APP_URL.rstrip('/')}/reset-password?uid={uid}&token={token}"
            notifications.password_reset(user, link)
            audit.record("auth.password_reset_requested", user, actor=user)
        return Response({"ok": True, "message": "If that email has an account, a reset link is on its way."})


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        try:
            uid = force_str(urlsafe_base64_decode(str(request.data.get("uid", ""))))
            user = User.objects.get(pk=uid, is_active=True)
        except (ValueError, TypeError, OverflowError, User.DoesNotExist):
            user = None
        if user is None or not default_token_generator.check_token(user, str(request.data.get("token", ""))):
            return Response({"detail": "This reset link is invalid or has expired. Request a new one."}, status=400)
        new = str(request.data.get("password", ""))
        try:
            validate_password(new, user)
        except DjangoValidationError as exc:
            return Response({"password": exc.messages}, status=400)
        user.set_password(new)
        user.save()
        audit.record("auth.password_reset", user, actor=user)
        return Response({"ok": True})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        audit.record("auth.logout", request.user)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = UserSerializer(request.user, context={"request": request}).data
        data["accessible_clients"] = sorted(accessible_client_ids(request.user))
        data["totp_enabled"] = request.user.totp_enabled
        data["recovery_codes_left"] = len(request.user.recovery_codes or [])
        return Response(data)
