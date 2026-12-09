"""Client-level data isolation.

Rules:
* Platform admins (superuser / role=admin) see every client.
* Other Bizzangu staff see Bizzangu's internal client(s) plus clients they
  are assigned to.
* Client users see only their own client.
"""
from apps.clients.models import Client


def accessible_clients(user):
    if not user or not user.is_authenticated:
        return Client.objects.none()
    if user.is_platform_admin:
        return Client.objects.all()
    if user.is_bizzangu_staff:
        from django.db.models import Q

        return Client.objects.filter(Q(is_internal=True) | Q(assigned_staff=user)).distinct()
    if user.client_id:
        return Client.objects.filter(pk=user.client_id)
    return Client.objects.none()


def accessible_client_ids(user):
    return set(accessible_clients(user).values_list("pk", flat=True))


def can_access_client(user, client_or_id):
    client_id = getattr(client_or_id, "pk", client_or_id)
    return client_id in accessible_client_ids(user)
