from django.db import transaction
from django.utils import timezone

from apps.core import audit

from .models import ALLOWED_TRANSITIONS, Order, OrderStatus, OrderStatusHistory


class TransitionError(Exception):
    pass


@transaction.atomic
def transition(order: Order, new_status: str, *, user=None, note="", source="user",
               payment_reference="", payment_source="") -> Order:
    """Move an order to a new status, enforcing the lifecycle and recording history.

    Moving to PAID requires independent payment verification: a payment
    reference plus a payment source (marketplace, gateway, manual or demo).
    """
    order = Order.objects.select_for_update().get(pk=order.pk)
    current = OrderStatus(order.status)
    target = OrderStatus(new_status)
    if target == current:
        return order
    if target not in ALLOWED_TRANSITIONS[current]:
        raise TransitionError(f"Cannot move order {order.reference} from '{current.label}' to '{target.label}'.")

    update_fields = ["status", "updated_at"]
    if target == OrderStatus.PAID:
        payment_reference = payment_reference or order.payment_reference
        payment_source = payment_source or order.payment_source
        if not payment_reference or not payment_source:
            raise TransitionError("Marking an order as paid needs a payment reference and how it was verified.")
        if payment_source == Order.PaymentSource.DEMO and not order.is_demo:
            raise TransitionError("Demo payment verification can only be used on demonstration orders.")
        order.payment_reference = payment_reference
        order.payment_source = payment_source
        order.payment_verified_by = user
        order.paid_at = timezone.now()
        update_fields += ["payment_reference", "payment_source", "payment_verified_by", "paid_at"]
    if target == OrderStatus.REFUNDED and order.refunded_amount == 0:
        order.refunded_amount = order.total
        update_fields.append("refunded_amount")

    order.status = target
    order.save(update_fields=update_fields)
    OrderStatusHistory.objects.create(order=order, from_status=current, to_status=target,
                                      changed_by=user, source=source, note=note)
    audit.record("order.status", order, actor=user, changes={"status": {"from": current, "to": target}},
                 summary=f"{order.reference}: {current.label} → {target.label}")
    if target == OrderStatus.PAID:
        from apps.procurement.services import on_order_paid

        on_order_paid(order)
    return order


def record_initial_status(order: Order, *, user=None, source="user", note="Order created"):
    OrderStatusHistory.objects.create(order=order, from_status="", to_status=order.status,
                                      changed_by=user, source=source, note=note)
