"""Automatic purchasing.

When a customer order is paid:
1. Group its lines by supplier and create one purchase order per supplier.
2. For suppliers with an API connection and automatic ordering switched on:
   get a live quote → check profit, daily spend and currency → place and pay
   the supplier order. Anything unusual waits for a person ("needs review").
3. Poll the supplier for tracking; when it arrives, create the shipment, mark
   the customer order shipped, email the customer and update the marketplace.
Demo orders are never sent to a real supplier.
"""
import logging
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.connect.adapters import AdapterError, AuthorisationExpired, get_adapter
from apps.connect.adapters.suppliers import ShipTo, SupplierLine
from apps.core import audit, notifications
from apps.orders.models import Order, OrderStatus, Shipment

from .models import PurchaseEvent, PurchaseOrder, PurchaseOrderLine

logger = logging.getLogger("bizzangu")
CENT = Decimal("0.01")
RETRY_DELAYS = [5, 15, 60, 180, 720]  # minutes


def _event(po, kind, message, actor=None):
    PurchaseEvent.objects.create(purchase_order=po, kind=kind, message=message[:2000], actor=actor)


def _new_reference():
    return f"PO-{timezone.now():%y%m%d}-{secrets.token_hex(3).upper()}"


def min_margin():
    return Decimal(str(getattr(settings, "PROCUREMENT_MIN_MARGIN", "0")))


def convert(amount: Decimal, from_cur: str, to_cur: str):
    """Convert with configured rates (PROCUREMENT_FX_RATES, e.g. {"EUR_USD": "1.08"}). None if unknown."""
    if from_cur == to_cur:
        return amount
    rates = getattr(settings, "PROCUREMENT_FX_RATES", {}) or {}
    if f"{from_cur}_{to_cur}" in rates:
        return (amount * Decimal(str(rates[f"{from_cur}_{to_cur}"]))).quantize(CENT)
    if f"{to_cur}_{from_cur}" in rates:
        return (amount / Decimal(str(rates[f"{to_cur}_{from_cur}"]))).quantize(CENT)
    return None


def _auto_enabled_for(order):
    if not getattr(settings, "PROCUREMENT_AUTO", True):
        return False
    if order.channel in ("bizzangu_store", "manual"):
        return True
    return bool(order.connection and order.connection.auto_order)


# ------------------------------------------------------------------ 1. create purchase orders
@transaction.atomic
def create_purchase_orders(order: Order):
    """Idempotent: safe to call more than once for the same order."""
    if order.purchase_orders.exists():
        return list(order.purchase_orders.all())
    groups = {}
    for item in order.items.select_related("supplier_offer__supplier__connection", "product"):
        offer = item.supplier_offer or (item.product.primary_offer if item.product else None)
        supplier = offer.supplier if offer else None
        groups.setdefault(supplier, []).append((item, offer))
    revenue_base = order.total - order.tax - order.channel_fees
    created = []
    for supplier, items in groups.items():
        conn = supplier.connection if supplier else None
        can_auto = bool(conn and conn.auto_order and conn.status == "active" and all(o and o.supplier_product_ref for _, o in items))
        auto = can_auto and _auto_enabled_for(order) and not order.is_demo
        share = sum((i.line_total for i, _ in items), Decimal("0"))
        allocated = (revenue_base * share / order.subtotal).quantize(CENT) if order.subtotal else Decimal("0")
        po = PurchaseOrder.objects.create(
            client=order.client, reference=_new_reference(), order=order, supplier=supplier, connection=conn,
            automatic=auto, status=PurchaseOrder.Status.PENDING if auto else PurchaseOrder.Status.MANUAL,
            expected_cost=sum(((o.landed_cost if o else Decimal("0")) * i.quantity for i, o in items), Decimal("0")),
            cost_currency=(items[0][1].currency if items[0][1] else order.currency),
            revenue_allocated=allocated, revenue_currency=order.currency,
        )
        for item, offer in items:
            PurchaseOrderLine.objects.create(purchase_order=po, order_item=item, quantity=item.quantity,
                                             supplier_ref=offer.supplier_product_ref if offer else "",
                                             supplier_url=_offer_link(offer),
                                             expected_unit_cost=offer.landed_cost if offer else Decimal("0"))
        if order.is_demo:
            _event(po, "created", "Demo order — never sent to a real supplier. Shown here so you can see the workflow.")
        elif auto:
            _event(po, "created", f"Will be ordered automatically from {supplier.name}.")
        else:
            why = ("no supplier linked to these products" if not supplier else
                   "supplier has no API connection" if not conn else
                   "automatic ordering is switched off for this supplier" if not conn.auto_order else
                   "a product has no supplier variant ID" if not can_auto else "automatic ordering is off for this channel")
            _event(po, "created", f"Place this order manually ({why}).")
        created.append(po)
    return created


def _offer_link(offer):
    """Best link staff can open to buy this item by hand."""
    if not offer:
        return ""
    if offer.supplier_product_url:
        return offer.supplier_product_url
    ref = (offer.supplier_product_ref or "").strip()
    return ref if ref.startswith(("http://", "https://")) else ""


def on_order_paid(order: Order):
    """Hook called once an order becomes paid (store, manual or marketplace)."""
    try:
        pos = create_purchase_orders(order)
    except IntegrityError:
        return
    auto_ids = [po.pk for po in pos if po.status == PurchaseOrder.Status.PENDING]
    if auto_ids:
        transaction.on_commit(lambda: [process(pk) for pk in auto_ids])


# ------------------------------------------------------------------ 2. place automatically
def _ship_to(order):
    a = order.shipping_address or {}
    c = order.customer
    return ShipTo(name=(c.name if c else "") or "Customer", line1=a.get("line1", ""), line2=a.get("line2", ""),
                  city=a.get("city", ""), region=a.get("region", ""), postcode=a.get("postcode", ""),
                  country=(a.get("country") or (c.country if c else "")).upper(), phone=(c.phone if c else ""),
                  email=(c.email if c else ""))


def _spent_today(conn):
    start = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    return PurchaseOrder.objects.filter(connection=conn, placed_at__gte=start,
                                        status__in=[PurchaseOrder.Status.PLACED, PurchaseOrder.Status.PAID,
                                                    PurchaseOrder.Status.SHIPPED]).aggregate(s=Sum("actual_cost"))["s"] or Decimal("0")


def _review(po, reason, notify=True):
    po.status, po.review_reason = PurchaseOrder.Status.NEEDS_REVIEW, reason[:300]
    po.save(update_fields=["status", "review_reason", "updated_at"])
    _event(po, "review", reason)
    if notify:
        notifications.purchase_needs_review(po)


def process(po_id, *, override_checks=False, actor=None):
    """Quote, check and place one purchase order. Safe to call repeatedly."""
    with transaction.atomic():
        po = PurchaseOrder.objects.select_for_update(of=("self",)).select_related("order__customer", "connection", "supplier").get(pk=po_id)
        allowed = {PurchaseOrder.Status.PENDING, PurchaseOrder.Status.FAILED}
        if override_checks:
            allowed.add(PurchaseOrder.Status.NEEDS_REVIEW)
        if po.status not in allowed:
            return po
        if po.order.is_demo:
            _review(po, "Demo order — not sent to a supplier.", notify=False)
            return po
        if po.order.status not in (OrderStatus.PAID, OrderStatus.PROCESSING, OrderStatus.SUPPLIER_CONFIRMED):
            _review(po, f"Customer order is '{po.order.get_status_display()}', not paid — not ordering.", notify=False)
            return po
        po.status = PurchaseOrder.Status.PLACING
        po.attempts += 1
        po.save(update_fields=["status", "attempts", "updated_at"])

    adapter = get_adapter(po.connection)
    lines = [SupplierLine(ref=l.supplier_ref, quantity=l.quantity, title=l.order_item.title) for l in po.lines.select_related("order_item")]
    ship_to = _ship_to(po.order)
    try:
        if not (ship_to.line1 and ship_to.city and ship_to.country):
            _review(po, "The customer's delivery address is incomplete.")
            return po
        quote = adapter.quote(lines, ship_to)
        po.quoted_cost, po.cost_currency, po.logistic_name = quote.total, quote.currency, quote.logistic_name
        po.save(update_fields=["quoted_cost", "cost_currency", "logistic_name", "updated_at"])
        _event(po, "quoted", f"Supplier quote {quote.currency} {quote.total} ({quote.product_cost} goods + {quote.shipping_cost} "
                             f"shipping via {quote.logistic_name or 'cheapest method'}).", actor)

        if not override_checks:
            cost_in_revenue_cur = convert(quote.total, quote.currency, po.revenue_currency)
            if cost_in_revenue_cur is None:
                _review(po, f"No exchange rate from {quote.currency} to {po.revenue_currency} configured (PROCUREMENT_FX_RATES).")
                return po
            margin = po.revenue_allocated - cost_in_revenue_cur
            if margin < min_margin():
                _review(po, f"Profit would be {po.revenue_currency} {margin:.2f}, below the minimum of {min_margin():.2f}. "
                            f"Customer paid {po.revenue_allocated}; supplier wants {cost_in_revenue_cur}.")
                return po
            if _spent_today(po.connection) + quote.total > po.connection.daily_spend_limit:
                _review(po, f"Today's automatic spend limit ({quote.currency} {po.connection.daily_spend_limit}) would be exceeded.")
                return po

        result = adapter.place_order(po.reference, lines, ship_to, quote)
    except AuthorisationExpired as exc:
        _review(po, f"Supplier connection needs reconnecting: {exc}")
        return po
    except AdapterError as exc:
        return _failed(po, str(exc))
    except Exception as exc:  # network etc.
        logger.exception("Purchase order %s failed", po.reference)
        return _failed(po, f"Unexpected error: {exc}")

    po.supplier_order_id, po.actual_cost, po.cost_currency = result.supplier_order_id, result.total_cost, result.currency
    po.supplier_status = result.status
    po.status = PurchaseOrder.Status.PAID if result.paid else PurchaseOrder.Status.PLACED
    po.placed_at, po.last_error, po.next_attempt_at = timezone.now(), "", None
    if override_checks and actor:
        po.approved_by = actor
    po.save()
    _event(po, "placed", f"Supplier order {result.supplier_order_id} placed"
                         f"{' and paid' if result.paid else ' — payment not confirmed yet, check your supplier balance'} "
                         f"({result.currency} {result.total_cost}).", actor)
    audit.record("purchase.placed", po, actor=actor, summary=f"{po.reference} → {po.supplier} {result.supplier_order_id}")
    if not result.paid:
        notifications.purchase_needs_review(po, "The supplier order was created but not paid. Top up your supplier balance and pay it there.")
    _advance_customer_order(po.order)
    return po


def _failed(po, message):
    delay = RETRY_DELAYS[min(po.attempts - 1, len(RETRY_DELAYS) - 1)]
    if po.attempts >= len(RETRY_DELAYS):
        _review(po, f"Gave up after {po.attempts} attempts. Last error: {message}")
        return po
    po.status, po.last_error = PurchaseOrder.Status.FAILED, message[:2000]
    po.next_attempt_at = timezone.now() + timedelta(minutes=delay)
    po.save(update_fields=["status", "last_error", "next_attempt_at", "updated_at"])
    _event(po, "failed", f"{message} — retrying in {delay} minutes.")
    return po


def _advance_customer_order(order):
    """Move the customer order forward once all its purchase orders are placed."""
    from apps.orders.services import TransitionError, transition

    order.refresh_from_db()
    pos = list(order.purchase_orders.all())
    if not pos or any(p.status in PurchaseOrder.OPEN or p.status == PurchaseOrder.Status.PLACING for p in pos):
        return
    try:
        if order.status == OrderStatus.PAID:
            transition(order, OrderStatus.PROCESSING, source="procurement", note="Supplier orders placed")
        order.refresh_from_db()
        if order.status == OrderStatus.PROCESSING:
            refs = ", ".join(f"{p.supplier}: {p.supplier_order_id}" for p in pos if p.supplier_order_id)
            transition(order, OrderStatus.SUPPLIER_CONFIRMED, source="procurement", note=f"Supplier confirmed ({refs})")
    except TransitionError:
        logger.warning("Could not advance %s after purchasing", order.reference)


# ------------------------------------------------------------------ 3. tracking
def sync_tracking(po: PurchaseOrder):
    if po.status not in (PurchaseOrder.Status.PLACED, PurchaseOrder.Status.PAID) or not po.connection:
        return po
    try:
        st = get_adapter(po.connection).order_status(po.supplier_order_id, po.reference)
    except AdapterError as exc:
        po.last_error = str(exc)[:2000]
        po.save(update_fields=["last_error", "updated_at"])
        return po
    po.supplier_status = st.status
    if st.cancelled:
        po.save(update_fields=["supplier_status", "updated_at"])
        _review(po, "The supplier cancelled this order. Re-order or refund the customer.")
        return po
    if not st.shipped:
        po.save(update_fields=["supplier_status", "updated_at"])
        return po
    po.status, po.tracking_number, po.carrier, po.tracking_url = PurchaseOrder.Status.SHIPPED, st.tracking_number, st.carrier, st.tracking_url
    po.shipped_at = timezone.now()
    po.save()
    _event(po, "shipped", f"Supplier shipped with {st.carrier or 'carrier'} — tracking {st.tracking_number or 'pending'}.")
    shipment = Shipment.objects.create(client=po.client, order=po.order, supplier=po.supplier, carrier=st.carrier,
                                       tracking_number=st.tracking_number, tracking_url=st.tracking_url,
                                       status=Shipment.Status.SHIPPED, shipped_at=timezone.now())
    notifications.shipment_update(shipment)
    if po.order.connection_id:
        from apps.connect.services import push_tracking

        push_tracking(shipment)
    _mark_shipped_if_complete(po.order)
    return po


def _mark_shipped_if_complete(order):
    from apps.orders.services import TransitionError, transition

    order.refresh_from_db()
    if all(p.status in (PurchaseOrder.Status.SHIPPED, PurchaseOrder.Status.CANCELLED) for p in order.purchase_orders.all()):
        try:
            if order.status == OrderStatus.PAID:
                transition(order, OrderStatus.PROCESSING, source="procurement")
                order.refresh_from_db()
            if order.status == OrderStatus.PROCESSING:
                transition(order, OrderStatus.SUPPLIER_CONFIRMED, source="procurement")
                order.refresh_from_db()
            if order.status == OrderStatus.SUPPLIER_CONFIRMED:
                transition(order, OrderStatus.SHIPPED, source="procurement", note="All supplier parcels shipped")
        except TransitionError:
            logger.warning("Could not mark %s shipped", order.reference)


# ------------------------------------------------------------------ staff actions
def approve(po, user):
    _event(po, "approved", "Approved by staff despite the safety checks.", user)
    return process(po.pk, override_checks=True, actor=user)


def retry(po, user):
    if po.status in (PurchaseOrder.Status.NEEDS_REVIEW, PurchaseOrder.Status.FAILED):
        po.status = PurchaseOrder.Status.PENDING
        po.review_reason = ""
        po.save(update_fields=["status", "review_reason", "updated_at"])
        _event(po, "retry", "Retry requested.", user)
    return process(po.pk, actor=user)


def claim(po, user):
    """A staff member is buying this order on the supplier's website right now."""
    if po.status not in (PurchaseOrder.Status.MANUAL, PurchaseOrder.Status.NEEDS_REVIEW, PurchaseOrder.Status.FAILED):
        raise ValueError("This order is not waiting to be placed by hand.")
    if po.order.is_demo:
        _event(po, "claimed", f"{user.username} is practising with this demo order.", user)
        return po
    po.status, po.automatic, po.approved_by = PurchaseOrder.Status.PLACING, False, user
    po.save(update_fields=["status", "automatic", "approved_by", "updated_at"])
    _event(po, "claimed", f"{user.username} is placing this order on the supplier's website.", user)
    return po


def release(po, user):
    """Undo a claim, back to the manual queue."""
    if po.status == PurchaseOrder.Status.PLACING and not po.automatic:
        po.status = PurchaseOrder.Status.MANUAL
        po.save(update_fields=["status", "updated_at"])
        _event(po, "released", f"{user.username} put this order back in the manual queue.", user)
    return po


def mark_placed_manually(po, user, supplier_order_id, actual_cost=None, tracking_number="", carrier="", tracking_url=""):
    po.supplier_order_id = supplier_order_id
    po.actual_cost = actual_cost
    po.status = PurchaseOrder.Status.PAID
    po.automatic = False
    po.placed_at = timezone.now()
    po.review_reason = ""
    po.save()
    _event(po, "placed", f"Placed manually by {user.username} as {supplier_order_id}.", user)
    for line in po.lines.select_related("order_item"):
        item = line.order_item
        item.supplier_order_ref = supplier_order_id
        item.save(update_fields=["supplier_order_ref", "updated_at"])
    _advance_customer_order(po.order)
    if tracking_number:
        add_tracking(po, user, tracking_number, carrier, tracking_url)
    return po


def add_tracking(po, user, tracking_number, carrier="", tracking_url=""):
    """Record tracking for an order placed by hand (or correct it); emails the customer."""
    if po.status not in (PurchaseOrder.Status.PLACED, PurchaseOrder.Status.PAID, PurchaseOrder.Status.SHIPPED):
        raise ValueError("Record the supplier order first, then add tracking.")
    shipment = Shipment.objects.filter(order=po.order, supplier=po.supplier, tracking_number=tracking_number).first()
    if not shipment:
        shipment = Shipment.objects.create(client=po.client, order=po.order, supplier=po.supplier, carrier=carrier,
                                           tracking_number=tracking_number, tracking_url=tracking_url,
                                           status=Shipment.Status.SHIPPED, shipped_at=timezone.now())
        notifications.shipment_update(shipment)
    po.status, po.tracking_number, po.carrier = PurchaseOrder.Status.SHIPPED, tracking_number, carrier
    po.tracking_url = tracking_url or po.tracking_url
    po.shipped_at = po.shipped_at or timezone.now()
    po.save()
    _event(po, "shipped", f"Tracking added: {carrier} {tracking_number}".strip(), user)
    _mark_shipped_if_complete(po.order)
    return po


def cancel(po, user, reason=""):
    if po.status in (PurchaseOrder.Status.PLACED, PurchaseOrder.Status.PAID, PurchaseOrder.Status.SHIPPED):
        raise ValueError("This order was already sent to the supplier; cancel it with the supplier first.")
    po.status = PurchaseOrder.Status.CANCELLED
    po.save(update_fields=["status", "updated_at"])
    _event(po, "cancelled", reason or "Cancelled by staff.", user)
    return po


# ------------------------------------------------------------------ worker
def run_due():
    now = timezone.now()
    for po in PurchaseOrder.objects.filter(status=PurchaseOrder.Status.PENDING)[:50]:
        process(po.pk)
    for po in PurchaseOrder.objects.filter(status=PurchaseOrder.Status.FAILED, next_attempt_at__lte=now)[:50]:
        process(po.pk)
    for po in PurchaseOrder.objects.filter(status__in=[PurchaseOrder.Status.PLACED, PurchaseOrder.Status.PAID],
                                           automatic=True).select_related("connection", "order")[:200]:
        sync_tracking(po)
