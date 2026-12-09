from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, BasePermission
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import Role
from apps.core import notifications
from apps.core.viewsets import AuditedModelViewSet

from .models import Enquiry


class IsBizzanguStaff(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated and u.is_bizzangu_staff):
            return False
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return True
        return u.is_platform_admin or u.role in view.write_roles


class EnquirySerializer(serializers.ModelSerializer):
    service_label = serializers.CharField(source="get_service_interest_display", read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.username", default=None, read_only=True)

    class Meta:
        model = Enquiry
        fields = ["id", "name", "email", "company", "country", "phone", "service_interest", "service_label",
                  "budget", "message", "status", "assigned_to", "assigned_to_name", "converted_client",
                  "internal_notes", "source_page", "created_at", "updated_at"]
        read_only_fields = ["name", "email", "company", "country", "phone", "service_interest", "budget",
                            "message", "source_page", "created_at"]


class EnquiryViewSet(AuditedModelViewSet):
    queryset = Enquiry.objects.select_related("assigned_to")
    serializer_class = EnquirySerializer
    permission_classes = [IsBizzanguStaff]
    write_roles = {Role.STORE_MANAGER, Role.MARKETING, Role.SUPPORT_AGENT}
    filterset_fields = ["status", "service_interest", "assigned_to"]
    search_fields = ["name", "email", "company", "message"]
    http_method_names = ["get", "patch", "head", "options"]


class PublicEnquirySerializer(serializers.ModelSerializer):
    website = serializers.CharField(required=False, allow_blank=True, write_only=True)  # honeypot
    consent = serializers.BooleanField(write_only=True)

    class Meta:
        model = Enquiry
        fields = ["name", "email", "company", "country", "phone", "service_interest", "budget", "message",
                  "source_page", "website", "consent"]

    def validate_consent(self, v):
        if not v:
            raise serializers.ValidationError("Please agree to be contacted about your enquiry.")
        return v

    def validate_message(self, v):
        if len(v.strip()) < 10:
            raise serializers.ValidationError("Please tell us a little more (at least 10 characters).")
        return v


class PublicEnquiryView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_form"

    def post(self, request):
        s = PublicEnquirySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = dict(s.validated_data)
        honeypot = data.pop("website", "")
        data.pop("consent")
        ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip() or request.META.get("REMOTE_ADDR"))
        enquiry = Enquiry.objects.create(**data, ip_address=ip or None,
                                         status=Enquiry.Status.SPAM if honeypot else Enquiry.Status.NEW)
        if not honeypot:
            notifications.enquiry_received(enquiry)
        return Response({"ok": True, "message": "Thank you — we will reply within one business day."},
                        status=status.HTTP_201_CREATED)
