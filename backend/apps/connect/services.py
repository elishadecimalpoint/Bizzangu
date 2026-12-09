"""Bizzangu Connect business logic: authorisation and synchronisation."""
import logging
import secrets
from datetime import timedelta
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core import audit
from apps.orders.models import ALLOWED_TRANSITIONS, PAID_STATUSES, Customer, Order, OrderItem, OrderStatus, OrderStatusHistory
from apps.orders.services import TransitionError, record_initial_status, transition
from apps.products.models import Listing, Product

from .adapters import AdapterError, AuthorisationExpired, NotSupported, get_adapter, get_adapter_class
from .models import IntegrationError, MarketplaceConnection, OAuthState, SyncRun

logger = logging.getLogger("bizzangu")

# Forward order of the lifecycle; sync never moves an order backwards.
LIFECYCLE_RANK = {s: i for i, s in enumerate([
    OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING, OrderStatus.PAID, OrderStatus.PROCESSING,
    OrderStatus.SUPPLIER_CONFIRMED, OrderStatus.SHIPPED, OrderStatus.IN_TRANSIT, OrderStatus.DELIVERED,
])}
TERMINAL_OVERRIDES = {OrderStatus.CANCELLED, OrderStatus.REFUND_PENDING, OrderStatus.REFUNDED}


# ---------------------------------------------------------------- authorisation
def start_authorisation(*, user, client, platform, store_url=""):
    """Returns (authorization_url | None, connection | None)."""
    adapter_cls = get_adapter_class(platform)
    if adapter_cls.auth_type == "unavailable":
        raise NotSupported(adapter_cls.unavailable_reason)
    if not adapter_cls.is_configured():
        raise NotSupported(f"{adapter_cls.label} app credentials are not configured on this server yet.")
    if adapter_cls.auth_type == "instant":
        conn = MarketplaceConnection.objects.create(
            client=client, platform=platform, display_name=f"{adapter_cls.label} ({client.code})",
            connected_by=user, is_demo=True)
        audit.record("connection.connect", conn, actor=user)
        return None, conn
    state = OAuthState.objects.create(state=secrets.token_urlsafe(32), client=client, platform=platform,
                                      user=user, extra={"store_url": store_url})
    return adapter_cls.authorization_url(state.state, store_url=store_url), None


def connect_supplier(*, user, client, platform, api_key, is_sandbox=False):
    """API-key suppliers (CJ, BigBuy): validate the key, store it encrypted, create the linked Supplier."""
    from apps.suppliers.models import Supplier

    adapter_cls = get_adapter_class(platform)
    if not api_key or len(api_key.strip()) < 8:
        raise AdapterError("Paste the API key from your supplier account.")
    probe = MarketplaceConnection(client=client, platform=platform, is_sandbox=is_sandbox)
    tokens = adapter_cls(probe).connect_api_key(api_key)
    now = timezone.now()
    conn = MarketplaceConnection.objects.filter(client=client, platform=platform).first() or \
        MarketplaceConnection(client=client, platform=platform)
    conn.display_name = f"{adapter_cls.label}{' (sandbox)' if is_sandbox else ''}"
    conn.status, conn.connected_by, conn.connected_at, conn.last_error = MarketplaceConnection.Status.ACTIVE, user, now, ""
    conn.is_sandbox = is_sandbox
    conn.api_key = api_key.strip()
    conn.access_token = tokens.access_token
    conn.refresh_token = tokens.refresh_token
    conn.token_expires_at = now + timedelta(seconds=tokens.expires_in) if tokens.expires_in else None
    conn.ship_from_country = conn.ship_from_country or ("CN" if platform == "cjdropshipping" else "ES")
    if platform == "bigbuy" and not conn.payment_method:
        conn.payment_method = "moneybox"
    conn.save()
    Supplier.objects.update_or_create(
        client=client, name=adapter_cls.label,
        defaults={"source": platform, "connection": conn, "is_active": True, "verification_status": "verified",
                  "store_url": {"cjdropshipping": "https://cjdropshipping.com", "bigbuy": "https://www.bigbuy.eu"}.get(platform, "")})
    audit.record("connection.connect", conn, actor=user)
    return conn


def import_supplier_product(conn, product_id, *, markup=Decimal("2.5"), variant_refs=None, publish=False, user=None):
    """Create catalogue products (one per supplier variant) with a primary supplier offer."""
    from django.utils.text import slugify

    from apps.products.models import Listing, Product, SupplierOffer
    from apps.suppliers.models import Supplier

    adapter = get_adapter(conn)
    sp = adapter.fetch_product(str(product_id).strip())
    supplier = Supplier.objects.filter(client=conn.client, connection=conn).first()
    created = []
    variants = [v for v in sp.variants if not variant_refs or v.ref in variant_refs][:25]
    if not variants:
        raise AdapterError("That product has no variants to import.")
    for i, v in enumerate(variants, 1):
        base_sku = f"{conn.platform[:2].upper()}-{slugify(sp.product_id)[:14]}".upper()
        sku = base_sku if len(variants) == 1 else f"{base_sku}-{i}"
        if Product.objects.filter(client=conn.client, sku=sku).exists():
            continue
        price = (v.cost * markup).quantize(Decimal("1")) - Decimal("0.01") if v.cost else None
        name = sp.name if len(variants) == 1 or v.name == sp.name else f"{sp.name} — {v.name}"
        p = Product.objects.create(client=conn.client, sku=sku, name=name[:255], description=sp.description,
                                   image_urls=[v.image] + sp.images if v.image else sp.images, selling_price=price,
                                   currency="USD" if sp.currency == "USD" else sp.currency,
                                   status=Product.Status.ACTIVE if publish else Product.Status.RESEARCH)
        SupplierOffer.objects.create(client=conn.client, product=p, supplier=supplier, supplier_product_ref=v.ref,
                                     purchase_cost=v.cost, shipping_cost=Decimal("0"), currency=sp.currency,
                                     is_primary=True, last_checked_at=timezone.now())
        if publish and price:
            Listing.objects.create(client=conn.client, product=p, channel="bizzangu_store", price=price,
                                   currency=p.currency, status=Listing.Status.ACTIVE)
        created.append(p)
    audit.record("supplier.import", conn, actor=user, summary=f"Imported {len(created)} product(s) from {conn.get_platform_display()} {product_id}")
    return created


def consume_state(state_value, platform, user=None):
    with transaction.atomic():
        st = OAuthState.objects.select_for_update().filter(state=state_value, platform=platform).first()
        if st is None or not st.is_valid:
            raise AdapterError("This authorisation link has expired or was already used. Please start again.")
        if user is not None and st.user_id != user.pk:
            raise AdapterError("This authorisation was started by a different user.")
        st.used_at = timezone.now()
        st.save(update_fields=["used_at"])
        return st


def complete_oauth(*, platform, params, user):
    st = consume_state(params.get("state", ""), platform, user)
    adapter_cls = get_adapter_class(platform)
    tokens = adapter_cls.exchange_code(params, st)
    now = timezone.now()
    defaults = {
        "display_name": tokens.display_name or f"{adapter_cls.label} account",
        "status": MarketplaceConnection.Status.ACTIVE,
        "connected_by": user, "connected_at": now, "last_error": "",
    }
    lookup = {"client": st.client, "platform": platform, "external_account_id": tokens.external_account_id}
    conn = MarketplaceConnection.objects.filter(**lookup).first() if tokens.external_account_id else None
    if conn is None:
        conn = MarketplaceConnection(**lookup, **defaults)
    else:
        for k, v in defaults.items():
            setattr(conn, k, v)
    conn.access_token = tokens.access_token
    conn.refresh_token = tokens.refresh_token or conn.refresh_token
    conn.token_expires_at = now + timedelta(seconds=tokens.expires_in) if tokens.expires_in else None
    conn.refresh_expires_at = now + timedelta(seconds=tokens.refresh_expires_in) if tokens.refresh_expires_in else None
    if platform == "ebay":
        conn.scopes = adapter_cls.config().get("scopes", [])
    if tokens.extra.get("base_url"):
        conn.base_url = tokens.extra["base_url"]
    if tokens.extra.get("scope"):
        conn.scopes = tokens.extra["scope"].split(",")
    conn.save()
    audit.record("connection.connect", conn, actor=user)
    return conn


def store_woocommerce_keys(payload):
    """Handles WooCommerce's server-to-server POST of newly generated keys."""
    st = OAuthState.objects.filter(state=str(payload.get("user_id", "")), platform="woocommerce").first()
    if st is None or not st.is_valid:
        raise AdapterError("Unknown or expired WooCommerce authorisation.")
    store_url = st.extra.get("store_url", "")
    conn, _ = MarketplaceConnection.objects.get_or_create(
        client=st.client, platform="woocommerce", external_account_id=store_url,
        defaults={"display_name": store_url.replace("https://", ""), "base_url": store_url, "connected_by": st.user})
    conn.base_url = store_url
    conn.api_key = payload.get("consumer_key", "")
    conn.api_secret = payload.get("consumer_secret", "")
    conn.status = MarketplaceConnection.Status.ACTIVE
    conn.last_error = ""
    conn.save()
    st.extra = {**st.extra, "connection_id": conn.pk}
    st.save(update_fields=["extra"])
    audit.record("connection.connect", conn, actor=st.user)
    return conn


def disconnect(conn, user):
    conn.wipe_credentials()
    conn.status = MarketplaceConnection.Status.DISCONNECTED
    conn.save()
    audit.record("connection.disconnect", conn, actor=user)


# ---------------------------------------------------------------- order sync
def _get_customer(conn, n):
    if not (n.customer_name or n.customer_email or n.customer_external_id):
        return None
    qs = Customer.objects.filter(client=conn.client, channel=conn.platform)
    cust = None
    if n.customer_external_id:
        cust = qs.filter(external_customer_id=n.customer_external_id).first()
    if cust is None and n.customer_email:
        cust = qs.filter(email__iexact=n.customer_email).first()
    if cust is None:
        cust = Customer.objects.create(
            client=conn.client, channel=conn.platform, name=n.customer_name or n.customer_email or "Marketplace buyer",
            email=n.customer_email, phone=n.customer_phone, external_customer_id=n.customer_external_id,
            country=n.shipping_address.get("country", ""), address=n.shipping_address, is_demo=conn.is_demo)
    return cust


def _match_product(conn, line):
    listing = None
    for ref in filter(None, [line.external_item_id, line.sku]):
        listing = Listing.objects.filter(connection=conn, external_id=ref).select_related("product").first()
        if listing:
            return listing.product, listing
    if line.sku:
        product = Product.objects.filter(client=conn.client, sku=line.sku).first()
        if product:
            return product, None
    return None, None


def apply_external_status(order, target, source, payment_reference=""):
    """Bring an order in line with the channel's status without ever regressing it."""
    current = OrderStatus(order.status)
    target = OrderStatus(target)
    if target == current or current in (OrderStatus.CANCELLED, OrderStatus.REFUNDED):
        return False
    pay_ref = order.payment_reference or payment_reference
    pay_src = order.payment_source or (Order.PaymentSource.DEMO if order.is_demo else Order.PaymentSource.MARKETPLACE)
    if target in ALLOWED_TRANSITIONS[current]:
        transition(order, target, source=source, note="Updated from channel",
                   payment_reference=pay_ref, payment_source=pay_src)
        return True
    forward = LIFECYCLE_RANK.get(target, -1) > LIFECYCLE_RANK.get(current, 99)
    if forward or target in TERMINAL_OVERRIDES:
        fields = ["status", "updated_at"]
        if target in PAID_STATUSES and target not in TERMINAL_OVERRIDES and not order.paid_at:
            order.payment_reference, order.payment_source, order.paid_at = pay_ref, pay_src, timezone.now()
            fields += ["payment_reference", "payment_source", "paid_at"]
        order.status = target
        order.save(update_fields=fields)
        OrderStatusHistory.objects.create(order=order, from_status=current, to_status=target, source=source,
                                          note="Channel reported a later status; intermediate steps skipped")
        return True
    return False


def _import_order(conn, n, run):
    source = f"sync:{conn.platform}"
    existing = Order.objects.filter(client=conn.client, channel=conn.platform,
                                    external_order_id=n.external_order_id).first()
    if existing:
        return "updated" if apply_external_status(existing, n.status, source, n.payment_reference) else "skipped"

    paid = n.paid and n.status not in (OrderStatus.PENDING, OrderStatus.PAYMENT_PENDING, OrderStatus.CANCELLED)
    with transaction.atomic():
        order = Order.objects.create(
            client=conn.client, channel=conn.platform, connection=conn, external_order_id=n.external_order_id,
            customer=_get_customer(conn, n), status=n.status, currency=n.currency, total=n.total,
            shipping_charged=n.shipping_charged, tax=n.tax, channel_fees=n.channel_fees,
            subtotal=n.total - n.shipping_charged - n.tax, placed_at=n.placed_at,
            shipping_address=n.shipping_address, is_demo=conn.is_demo,
            payment_reference=n.payment_reference if paid else "",
            payment_source=(Order.PaymentSource.DEMO if conn.is_demo else Order.PaymentSource.MARKETPLACE) if paid else "",
            paid_at=n.placed_at if paid else None,
        )
        for line in n.lines:
            product, listing = _match_product(conn, line)
            offer = product.primary_offer if product else None
            OrderItem.objects.create(
                order=order, product=product, listing=listing, supplier_offer=offer, title=line.title,
                external_line_id=line.external_line_id, external_sku=line.sku, quantity=line.quantity,
                unit_price=line.unit_price, unit_cost=offer.purchase_cost if offer else 0,
                unit_shipping_cost=offer.shipping_cost if offer else 0)
            if product is None:
                IntegrationError.objects.create(
                    connection=conn, sync_run=run, external_ref=n.external_order_id,
                    message=f"No catalogue product matched SKU '{line.sku}' / item '{line.external_item_id}'. "
                            "Costs for this line are zero until you link it.",
                    payload={"title": line.title, "sku": line.sku})
        record_initial_status(order, source=source, note=f"Imported from {conn.get_platform_display()} "
                                                         f"(channel status: {n.raw_status or n.status})")
        if order.status == OrderStatus.PAID:
            from apps.procurement.services import on_order_paid

            on_order_paid(order)
    return "created"


def sync_orders(conn, user=None):
    run = SyncRun.objects.create(connection=conn, kind=SyncRun.Kind.ORDERS, triggered_by=user)
    adapter = get_adapter(conn)
    started = timezone.now()
    since = conn.orders_synced_until - timedelta(minutes=10) if conn.orders_synced_until else None
    try:
        for n in adapter.fetch_orders(since):
            try:
                outcome = _import_order(conn, n, run)
            except (IntegrityError, TransitionError, ValueError) as exc:
                run.error_count += 1
                IntegrationError.objects.create(connection=conn, sync_run=run, external_ref=n.external_order_id,
                                                message=str(exc)[:1000])
                continue
            setattr(run, f"{outcome}_count", getattr(run, f"{outcome}_count") + 1)
        run.status = SyncRun.Status.PARTIAL if run.error_count else SyncRun.Status.SUCCESS
        conn.orders_synced_until = started
        conn.last_synced_at = timezone.now()
        conn.last_error = ""
        if conn.status == MarketplaceConnection.Status.ERROR:
            conn.status = MarketplaceConnection.Status.ACTIVE
    except AuthorisationExpired as exc:
        run.status, run.message = SyncRun.Status.FAILED, str(exc)
        conn.status, conn.last_error = MarketplaceConnection.Status.EXPIRED, str(exc)
    except (AdapterError, NotSupported) as exc:
        run.status, run.message = SyncRun.Status.FAILED, str(exc)
        conn.status, conn.last_error = MarketplaceConnection.Status.ERROR, str(exc)
    run.finished_at = timezone.now()
    run.save()
    conn.save()
    return run


# ---------------------------------------------------------------- listing sync
def sync_listings(conn, user=None):
    run = SyncRun.objects.create(connection=conn, kind=SyncRun.Kind.LISTINGS, triggered_by=user)
    adapter = get_adapter(conn)
    try:
        for item in adapter.fetch_listings():
            listing = Listing.objects.filter(connection=conn, external_id=item.external_id).first()
            if listing is None:
                product = Product.objects.filter(client=conn.client, sku=item.sku).first() if item.sku else None
                if product is None:
                    run.skipped_count += 1
                    IntegrationError.objects.create(
                        connection=conn, sync_run=run, external_ref=item.external_id,
                        message=f"Listing '{item.title}' (SKU '{item.sku}') has no matching catalogue product.",
                        payload={"sku": item.sku, "title": item.title})
                    continue
                listing = Listing(client=conn.client, product=product, connection=conn, channel=conn.platform,
                                  external_id=item.external_id, price=item.price or product.selling_price or 0)
                run.created_count += 1
            else:
                run.updated_count += 1
            listing.title = item.title
            listing.quantity = item.quantity
            listing.status = item.status
            if item.price is not None:
                listing.price = item.price
            listing.currency = item.currency
            listing.last_synced_at = timezone.now()
            listing.sync_error = ""
            listing.save()
        run.status = SyncRun.Status.SUCCESS
    except AuthorisationExpired as exc:
        run.status, run.message = SyncRun.Status.FAILED, str(exc)
        conn.status, conn.last_error = MarketplaceConnection.Status.EXPIRED, str(exc)
    except (AdapterError, NotSupported) as exc:
        run.status, run.message = SyncRun.Status.FAILED, str(exc)
    run.finished_at = timezone.now()
    run.save()
    conn.save()
    return run


# ---------------------------------------------------------------- tracking
def push_tracking(shipment):
    order = shipment.order
    conn = order.connection
    if conn is None or conn.status != MarketplaceConnection.Status.ACTIVE:
        return False, "The order's channel connection is not active."
    try:
        message = get_adapter(conn).push_tracking(order, shipment)
    except (AdapterError, NotSupported) as exc:
        shipment.channel_push_error = str(exc)
        shipment.save(update_fields=["channel_push_error", "updated_at"])
        IntegrationError.objects.create(connection=conn, external_ref=order.external_order_id, message=str(exc))
        return False, str(exc)
    shipment.pushed_to_channel_at = timezone.now()
    shipment.channel_push_error = ""
    shipment.save(update_fields=["pushed_to_channel_at", "channel_push_error", "updated_at"])
    audit.record("shipment.push_tracking", shipment)
    return True, message


# ---------------------------------------------------------------- privacy
def redact_customers(*, platform, external_ids=(), emails=(), connection=None):
    """Blank personal data for marketplace buyers who asked to be deleted.
    Order records are kept (financial history) but no longer identify the person."""
    from django.db.models import Q

    q = Q()
    for e in filter(None, external_ids):
        q |= Q(external_customer_id=e)
    for e in filter(None, emails):
        q |= Q(email__iexact=e)
    if not q:
        return 0
    qs = Customer.objects.filter(q, channel=platform)
    if connection is not None:
        qs = qs.filter(client=connection.client)
    count = 0
    for c in qs:
        c.name, c.email, c.phone, c.address, c.external_customer_id = "Deleted customer", "", "", {}, ""
        c.save(update_fields=["name", "email", "phone", "address", "external_customer_id", "updated_at"])
        Order.objects.filter(customer=c).update(shipping_address={})
        count += 1
    audit.record("privacy.redact", summary=f"Redacted {count} {platform} customer(s)")
    return count
