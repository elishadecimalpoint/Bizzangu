from django.conf import settings
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import CLIENT_ROLES, Role
from apps.clients.models import Client
from apps.core import notifications
from apps.core.viewsets import TenantPrimaryKeyRelatedField, TenantScopedViewSet
from apps.orders.models import Order

from .models import Ticket, TicketMessage


class MessageSerializer(serializers.ModelSerializer):
    author_display = serializers.SerializerMethodField()

    class Meta:
        model = TicketMessage
        fields = ["id", "author", "author_display", "body", "is_internal", "created_at"]

    def get_author_display(self, obj):
        if obj.author:
            return obj.author.get_full_name() or obj.author.username
        return obj.author_name or "Customer"


class TicketSerializer(serializers.ModelSerializer):
    order = TenantPrimaryKeyRelatedField(queryset=Order.objects.all(), required=False, allow_null=True)
    messages = serializers.SerializerMethodField()
    order_reference = serializers.CharField(source="order.reference", default=None, read_only=True)
    assigned_to_name = serializers.CharField(source="assigned_to.username", default=None, read_only=True)
    body = serializers.CharField(write_only=True, required=False, help_text="First message")

    class Meta:
        model = Ticket
        fields = ["id", "client", "subject", "category", "status", "priority", "requester_name", "requester_email",
                  "customer", "order", "order_reference", "assigned_to", "assigned_to_name", "created_by",
                  "resolved_at", "messages", "body", "created_at", "updated_at"]
        read_only_fields = ["created_by", "resolved_at", "customer"]
        extra_kwargs = {"client": {"required": False}}

    def get_messages(self, obj):
        msgs = obj.messages.all()
        user = self.context["request"].user
        if not user.is_bizzangu_staff:
            msgs = [m for m in msgs if not m.is_internal]
        return MessageSerializer(msgs, many=True).data

    def validate(self, attrs):
        user = self.context["request"].user
        if user.role in CLIENT_ROLES:
            for f in ("assigned_to", "priority"):
                attrs.pop(f, None)
        return attrs

    def create(self, validated_data):
        body = validated_data.pop("body", "")
        user = self.context["request"].user
        ticket = Ticket.objects.create(created_by=user, **validated_data)
        if body:
            TicketMessage.objects.create(ticket=ticket, author=user, body=body)
        return ticket

    def update(self, instance, validated_data):
        validated_data.pop("body", None)
        new_status = validated_data.get("status")
        if new_status in (Ticket.Status.RESOLVED, Ticket.Status.CLOSED) and not instance.resolved_at:
            instance.resolved_at = timezone.now()
        return super().update(instance, validated_data)


class ReplySerializer(serializers.Serializer):
    body = serializers.CharField(max_length=10000)
    is_internal = serializers.BooleanField(default=False)
    notify = serializers.BooleanField(default=True)


class TicketViewSet(TenantScopedViewSet):
    queryset = Ticket.objects.select_related("order", "assigned_to").prefetch_related("messages__author")
    serializer_class = TicketSerializer
    write_roles = {Role.SUPPORT_AGENT, Role.STORE_MANAGER, Role.ORDER_OFFICER, Role.CLIENT_OWNER, Role.CLIENT_STAFF}
    filterset_fields = ["status", "priority", "category", "assigned_to", "order"]
    search_fields = ["subject", "requester_email", "requester_name", "messages__body"]
    ordering_fields = ["updated_at", "created_at", "priority"]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        return super().get_queryset().distinct()

    @action(detail=True, methods=["post"])
    def reply(self, request, pk=None):
        ticket = self.get_object()
        s = ReplySerializer(data=request.data)
        s.is_valid(raise_exception=True)
        internal = s.validated_data["is_internal"] and request.user.is_bizzangu_staff
        msg = TicketMessage.objects.create(ticket=ticket, author=request.user, body=s.validated_data["body"],
                                           is_internal=internal)
        if request.user.is_bizzangu_staff and not internal:
            if ticket.status == Ticket.Status.OPEN:
                ticket.status = Ticket.Status.PENDING
            if s.validated_data["notify"]:
                notifications.ticket_reply(ticket, msg)
        elif not request.user.is_bizzangu_staff:
            ticket.status = Ticket.Status.OPEN
        ticket.save()
        return Response(self.get_serializer(ticket).data)


class PublicContactSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    category = serializers.ChoiceField(choices=Ticket.Category.choices, default=Ticket.Category.OTHER)
    order_reference = serializers.CharField(max_length=40, required=False, allow_blank=True, default="")
    message = serializers.CharField(min_length=10, max_length=5000)
    website = serializers.CharField(required=False, allow_blank=True, default="")  # honeypot


class StoreContactView(APIView):
    """Store customers' contact form → support ticket on the store's client."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public_form"

    def post(self, request):
        s = PublicContactSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        d = s.validated_data
        if d["website"]:
            return Response({"ok": True}, status=status.HTTP_201_CREATED)
        client = Client.objects.filter(code=settings.STORE_CLIENT_CODE).first()
        if client is None:
            return Response({"detail": "Support is not available right now."}, status=503)
        order = None
        if d["order_reference"]:
            order = Order.objects.filter(client=client, reference=d["order_reference"].strip().upper(),
                                         customer__email__iexact=d["email"]).first()
        ticket = Ticket.objects.create(
            client=client, subject=f"{Ticket.Category(d['category']).label}: {d['message'][:60]}",
            category=d["category"], requester_name=d["name"], requester_email=d["email"], order=order,
            customer=order.customer if order else None,
            priority=Ticket.Priority.HIGH if d["category"] == Ticket.Category.RETURN else Ticket.Priority.NORMAL)
        TicketMessage.objects.create(ticket=ticket, author_name=d["name"], body=d["message"])
        return Response({"ok": True, "ticket": ticket.pk,
                         "message": "Thanks — our support team will reply by email."}, status=status.HTTP_201_CREATED)
