from .middleware import get_current_request
from .models import AuditLog


def _client_ip(request):
    if request is None:
        return None
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def record(action, obj=None, *, actor=None, client=None, summary="", changes=None):
    """Write an audit entry. Never raises into business logic."""
    request = get_current_request()
    if actor is None and request is not None and getattr(request, "user", None) and request.user.is_authenticated:
        actor = request.user
    if client is None and obj is not None:
        client = getattr(obj, "client", None) if hasattr(obj, "client_id") else None
    try:
        return AuditLog.objects.create(
            actor=actor,
            client=client,
            action=action,
            object_type=obj._meta.label if obj is not None else "",
            object_id=str(obj.pk) if obj is not None and obj.pk is not None else "",
            summary=(summary or (str(obj) if obj is not None else ""))[:255],
            changes=changes or {},
            ip_address=_client_ip(request),
        )
    except Exception:  # pragma: no cover - audit must not break the request
        import logging

        logging.getLogger("bizzangu").exception("Failed to write audit log")
        return None
