from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie
from django.utils.decorators import method_decorator
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core import audit
from apps.core.permissions import RoleWritePermission
from apps.core.tenancy import accessible_client_ids
from apps.core.viewsets import AuditedModelViewSet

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
        user = authenticate(request, **s.validated_data)
        if user is None or not user.is_active:
            audit.record("auth.login_failed", summary=f"username={s.validated_data['username']}")
            return Response({"detail": "Invalid credentials."}, status=status.HTTP_400_BAD_REQUEST)
        login(request, user)
        audit.record("auth.login", user, actor=user, client=user.client)
        return Response(UserSerializer(user, context={"request": request}).data)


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
        return Response(data)
