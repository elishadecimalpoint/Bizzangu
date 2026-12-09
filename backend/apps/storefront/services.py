"""Checkout logic. Prices always come from the database, never from the browser."""
import logging
import secrets
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.clients.models import Client
from apps.core import notifications
from apps.core.choices import SalesChannel
from apps.orders.models import PAID_STATUSES, Customer, Order, OrderItem, OrderStatus
from apps.orders.services import TransitionError, record_initial_status, transition
from apps.products.models import Listing

from . import paystack
from .models import DiscountCode, Payment, ShippingZone, TaxRate

CENT = Decimal("0.01")

logger = logging.getLogger("bizzangu")
MAX_LINES = 30
MAX_QTY = 20


class CheckoutError(Exception):
    pass


def store_client():
    client = Client.objects.filter(code=settings.STORE_CLIENT_CODE).first()
    if client is None:
        raise CheckoutError("The store is not set up yet.")
    return client


def show_demo():
    return getattr(settings, "STORE_SHOW_DEMO", False)


def store_listings():
    qs = Listing.objects.filter(
        client__code=settings.STORE_CLIENT_CODE, channel=SalesChannel.BIZZANGU_STORE, status=Listing.Status.ACTIVE,
        currency=settings.STORE_CURRENCY, product__status="active",
    ).select_related("product", "product__category")
    if not show_demo():
        qs = qs.filter(product__is_demo=False)
    return qs


def _zone_for(client, country):
    zones = list(ShippingZone.objects.filter(client=client, is_active=True))
    if not zones:
        return None
    country = (country or "").upper()
    for z in zones:
        if country and country in [c.upper() for c in z.countries]:
            return z
    return next((z for z in zones if "*" in z.countries), None)


def _discount(client, code, subtotal, email=""):
    """Returns (DiscountCode|None, error message)."""
    code = (code or "").strip().upper()
    if not code:
        return None, ""
    d = DiscountCode.objects.filter(client=client, code=code, is_active=True).first()
    now = timezone.now()
    if d is None or (d.starts_at and d.starts_at > now) or (d.ends_at and d.ends_at < now):
        return None, "That discount code isn't valid."
    if d.max_uses is not None and d.uses >= d.max_uses:
        return None, "That discount code has been fully used."
    if subtotal < d.min_subtotal:
        return None, f"Spend {d.min_subtotal} or more to use this code."
    if d.once_per_customer and email and Order.objects.filter(
            client=client, discount_code=d.code, customer__email__iexact=email,
            status__in=PAID_STATUSES).exists():
        return None, "You've already used this code."
    return d, ""


def quote(items, country="", discount_code="", email=""):
    """items: [{"sku", "quantity"}] → lines, subtotal, discount, shipping, tax and total, all priced on the server."""
    if not items:
        raise CheckoutError("Your cart is empty.")
    if len(items) > MAX_LINES:
        raise CheckoutError("Too many different items in one order.")
    merged = {}
    for it in items:
        sku = str(it.get("sku", "")).strip()
        try:
            qty = int(it.get("quantity", 0))
        except (TypeError, ValueError):
            raise CheckoutError("Invalid quantity.")
        if not sku or qty < 1:
            raise CheckoutError("Invalid cart item.")
        merged[sku] = merged.get(sku, 0) + qty
    client = store_client()
    listings = {l.product.sku: l for l in store_listings().filter(product__sku__in=merged.keys())}
    lines, subtotal = [], Decimal("0")
    for sku, qty in merged.items():
        listing = listings.get(sku)
        if listing is None:
            raise CheckoutError(f"Item {sku} is no longer available.")
        if qty > MAX_QTY:
            raise CheckoutError(f"Maximum {MAX_QTY} of each item per order.")
        if listing.track_stock and qty > listing.quantity:
            raise CheckoutError(f"Only {max(listing.quantity, 0)} of {listing.product.name} left in stock.")
        line_total = listing.price * qty
        subtotal += line_total
        lines.append({"listing": listing, "product": listing.product, "quantity": qty,
                      "unit_price": listing.price, "line_total": line_total})

    zone = _zone_for(client, country)
    if zone is not None:
        shipping = Decimal("0") if zone.free_over is not None and subtotal >= zone.free_over else zone.rate
        delivery = zone.delivery_estimate
    else:
        free_over = Decimal(settings.STORE_FREE_SHIPPING_OVER or "0")
        shipping = Decimal("0") if free_over and subtotal >= free_over else Decimal(settings.STORE_FLAT_SHIPPING or "0")
        delivery = ""

    disc, disc_error = _discount(client, discount_code, subtotal, email)
    discount = Decimal("0")
    if disc is not None:
        if disc.kind == DiscountCode.Kind.PERCENT:
            discount = (subtotal * disc.value / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        elif disc.kind == DiscountCode.Kind.FIXED:
            discount = min(disc.value, subtotal)
        else:
            shipping = Decimal("0")

    tax, tax_label = Decimal("0"), ""
    rate = TaxRate.objects.filter(client=client, country=(country or "").upper(), is_active=True).first() if country else None
    if rate is not None:
        taxable = subtotal - discount + (shipping if rate.applies_to_shipping else Decimal("0"))
        tax = (taxable * rate.rate / 100).quantize(CENT, rounding=ROUND_HALF_UP)
        tax_label = f"{rate.name} {rate.rate.normalize():f}%"
    return {"lines": lines, "subtotal": subtotal, "discount": discount, "discount_code": disc.code if disc else "",
            "discount_error": disc_error, "shipping": shipping, "tax": tax, "tax_label": tax_label,
            "total": subtotal - discount + shipping + tax, "currency": settings.STORE_CURRENCY,
            "delivery_estimate": delivery, "shipping_zone": zone.name if zone else ""}


def _customer(client, data):
    email = data["email"].strip().lower()
    cust = Customer.objects.filter(client=client, channel=SalesChannel.BIZZANGU_STORE, email__iexact=email).first()
    address = {k: data.get(k, "") for k in ("line1", "line2", "city", "region", "postcode", "country")}
    if cust is None:
        cust = Customer.objects.create(client=client, channel=SalesChannel.BIZZANGU_STORE, name=data["name"],
                                       email=email, phone=data.get("phone", ""), country=address["country"],
                                       address=address)
    else:
        cust.name, cust.phone, cust.address, cust.country = data["name"], data.get("phone", ""), address, address["country"]
        cust.save(update_fields=["name", "phone", "address", "country", "updated_at"])
    return cust, address


@transaction.atomic
def create_order(items, customer_data, shopper=None):
    client = store_client()
    q = quote(items, customer_data.get("country", ""), customer_data.get("discount_code", ""), customer_data.get("email", ""))
    if customer_data.get("discount_code") and q["discount_error"]:
        raise CheckoutError(q["discount_error"])
    if shopper is not None:
        customer = shopper.customer
        address = {k: customer_data.get(k, "") for k in ("line1", "line2", "city", "region", "postcode", "country")}
        customer.address, customer.country = address, address["country"]
        customer.phone = customer_data.get("phone") or customer.phone
        customer.save(update_fields=["address", "country", "phone", "updated_at"])
    else:
        customer, address = _customer(client, customer_data)
    simulated = settings.STORE_SIMULATED_CHECKOUT
    order = Order.objects.create(
        client=client, channel=SalesChannel.BIZZANGU_STORE, customer=customer, currency=q["currency"],
        shipping_charged=q["shipping"], tax=q["tax"], discount_amount=q["discount"], discount_code=q["discount_code"],
        shipping_address=address, notes=customer_data.get("notes", "")[:1000],
        is_demo=simulated or any(l["product"].is_demo for l in q["lines"]),
    )
    for l in q["lines"]:
        offer = l["product"].primary_offer
        OrderItem.objects.create(order=order, product=l["product"], listing=l["listing"], supplier_offer=offer,
                                 title=l["product"].name, external_sku=l["product"].sku, quantity=l["quantity"],
                                 unit_price=l["unit_price"], unit_cost=offer.purchase_cost if offer else 0,
                                 unit_shipping_cost=offer.shipping_cost if offer else 0)
    order.recalculate_totals()
    record_initial_status(order, source="store", note="Placed on Bizzangu Store")
    transition(order, OrderStatus.PAYMENT_PENDING, source="store", note="Awaiting payment")
    return order


def to_minor(amount: Decimal) -> int:
    return int((amount * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def start_payment(order):
    reference = f"{order.reference}-{secrets.token_hex(2).upper()}"
    amount_minor = to_minor(order.total)
    if settings.STORE_SIMULATED_CHECKOUT:
        Payment.objects.create(order=order, provider=Payment.Provider.SIMULATED, reference=reference,
                               amount_minor=amount_minor, currency=order.currency)
        return {"simulated": True, "reference": reference,
                "redirect_url": f"{settings.STORE_URL}/checkout/complete?reference={reference}"}
    data = paystack.initialize(
        email=order.customer.email, amount_minor=amount_minor, currency=order.currency, reference=reference,
        callback_url=f"{settings.STORE_URL}/checkout/complete", metadata={"order_reference": order.reference})
    Payment.objects.create(order=order, provider=Payment.Provider.PAYSTACK, reference=reference,
                           amount_minor=amount_minor, currency=order.currency,
                           authorization_url=data.get("authorization_url", ""))
    return {"simulated": False, "reference": reference, "redirect_url": data["authorization_url"]}


def confirm_payment(reference):
    """Verify with Paystack and mark the order paid. Safe to call repeatedly."""
    payment = Payment.objects.select_related("order", "order__customer").filter(reference=reference).first()
    if payment is None:
        raise CheckoutError("Unknown payment reference.")
    if payment.status == Payment.Status.SUCCESS or payment.provider == Payment.Provider.SIMULATED:
        return payment
    data = paystack.verify(reference)
    payment.gateway_response = {k: data.get(k) for k in ("status", "amount", "currency", "id", "channel",
                                                         "gateway_response", "paid_at")}
    payment.provider_transaction_id = str(data.get("id", ""))
    payment.channel = data.get("channel") or ""
    status = data.get("status")
    if status == "success":
        if int(data.get("amount", -1)) != payment.amount_minor or data.get("currency") != payment.currency:
            payment.status = Payment.Status.MISMATCH
            logger.error("Paystack amount mismatch on %s", reference)
        else:
            with transaction.atomic():
                payment.status = Payment.Status.SUCCESS
                payment.verified_at = timezone.now()
                payment.save()
                order = payment.order
                if order.status in (OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING):
                    try:
                        transition(order, OrderStatus.PAID, source="paystack", note="Paystack payment verified",
                                   payment_reference=f"paystack:{reference}", payment_source=Order.PaymentSource.GATEWAY)
                    except TransitionError:
                        logger.exception("Could not mark %s paid", order.reference)
                    else:
                        order.refresh_from_db()
                        after_paid(order)
                        transaction.on_commit(lambda: notifications.order_confirmation(order))
            return payment
    elif status in ("failed", "reversed"):
        payment.status = Payment.Status.FAILED
    elif status == "abandoned":
        payment.status = Payment.Status.ABANDONED
    payment.save()
    return payment


def after_paid(order):
    """Count the discount use and reduce tracked stock once an order is paid."""
    from django.db.models import F

    if order.discount_code:
        DiscountCode.objects.filter(client=order.client, code=order.discount_code).update(uses=F("uses") + 1)
    for item in order.items.select_related("listing"):
        if item.listing_id and item.listing.track_stock:
            type(item.listing).objects.filter(pk=item.listing_id).update(quantity=F("quantity") - item.quantity)
