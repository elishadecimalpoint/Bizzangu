import hashlib
import hmac
import json
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import Role, User
from apps.clients.models import Client
from apps.connect.adapters.shopify import ShopifyAdapter, normalise_shop
from apps.enquiries.models import Enquiry
from apps.finance.models import Expense
from apps.orders.models import Order, OrderStatus
from apps.products.models import Listing, Product, SupplierOffer
from apps.sourcing.models import Quotation, SourcingRequest
from apps.storefront.models import Payment
from apps.suppliers.models import Supplier
from apps.support.models import Ticket

SECRET = "sk_test_dummy"


class StoreBase(APITestCase):
    def setUp(self):
        self.store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        sup = Supplier.objects.create(client=self.store, name="Sup")
        self.p = Product.objects.create(client=self.store, sku="BIZ-0001", name="Drawer Organiser",
                                        selling_price=Decimal("15"), status="active")
        SupplierOffer.objects.create(client=self.store, product=self.p, supplier=sup, purchase_cost=Decimal("5"),
                                     shipping_cost=Decimal("2"), is_primary=True)
        Listing.objects.create(client=self.store, product=self.p, channel="bizzangu_store", price=Decimal("15"),
                               status="active", quantity=10)
        self.demo = Product.objects.create(client=self.store, sku="DEMO-1", name="Demo", status="active", is_demo=True)
        Listing.objects.create(client=self.store, product=self.demo, channel="bizzangu_store", price=Decimal("9"),
                               status="active")

    def checkout_payload(self, **kw):
        return {"items": [{"sku": "BIZ-0001", "quantity": 2}], "name": "Jane Buyer", "email": "jane@example.com",
                "line1": "1 High St", "city": "Leeds", "country": "gb", "accept_terms": True, **kw}


@override_settings(PAYSTACK_SECRET_KEY=SECRET, STORE_FLAT_SHIPPING="4.99", STORE_FREE_SHIPPING_OVER="50")
class StorefrontTests(StoreBase):
    def test_catalogue_hides_demo_products(self):
        skus = [p["sku"] for p in self.client.get("/api/store/products/").json()]
        self.assertEqual(skus, ["BIZ-0001"])

    def test_quote_uses_server_prices(self):
        r = self.client.post("/api/store/quote/", {"items": [{"sku": "BIZ-0001", "quantity": 2, "price": "0.01"}]},
                             format="json").json()
        self.assertEqual((r["subtotal"], r["shipping"], r["total"]), ("30.00", "4.99", "34.99"))

    def _init_mock(self):
        m = mock.Mock(status_code=200, content=b"1")
        m.json.return_value = {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/x"}}
        return m

    def test_checkout_then_verify_marks_paid_once(self):
        with mock.patch("apps.storefront.paystack.requests.post", return_value=self._init_mock()) as post:
            r = self.client.post("/api/store/checkout/", self.checkout_payload(), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(post.call_args.kwargs["json"]["amount"], 3499)
        order = Order.objects.get(reference=r.json()["order_reference"])
        self.assertEqual(order.status, OrderStatus.PAYMENT_PENDING)
        ref = r.json()["reference"]

        ok = mock.Mock(status_code=200, content=b"1")
        ok.json.return_value = {"status": True, "data": {"status": "success", "amount": 3499, "currency": "USD", "id": 7}}
        with mock.patch("apps.storefront.paystack.requests.get", return_value=ok), \
                self.captureOnCommitCallbacks(execute=True):
            v = self.client.get(f"/api/store/checkout/verify/?reference={ref}").json()
            self.client.get(f"/api/store/checkout/verify/?reference={ref}")
        self.assertEqual(v["status"], "paid")
        order.refresh_from_db()
        self.assertEqual(order.payment_source, "gateway")
        self.assertEqual(order.status_history.filter(to_status="paid").count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_amount_mismatch_is_not_marked_paid(self):
        with mock.patch("apps.storefront.paystack.requests.post", return_value=self._init_mock()):
            ref = self.client.post("/api/store/checkout/", self.checkout_payload(), format="json").json()["reference"]
        bad = mock.Mock(status_code=200, content=b"1")
        bad.json.return_value = {"status": True, "data": {"status": "success", "amount": 100, "currency": "USD"}}
        with mock.patch("apps.storefront.paystack.requests.get", return_value=bad):
            self.client.get(f"/api/store/checkout/verify/?reference={ref}")
        self.assertEqual(Payment.objects.get(reference=ref).status, "mismatch")
        self.assertEqual(Order.objects.get().status, OrderStatus.PAYMENT_PENDING)

    def test_webhook_requires_valid_signature(self):
        body = json.dumps({"event": "charge.success", "data": {"reference": "x"}}).encode()
        r = self.client.post("/api/store/paystack/webhook/", body, content_type="application/json",
                             HTTP_X_PAYSTACK_SIGNATURE="bad")
        self.assertEqual(r.status_code, 401)
        sig = hmac.new(SECRET.encode(), body, hashlib.sha512).hexdigest()
        r = self.client.post("/api/store/paystack/webhook/", body, content_type="application/json",
                             HTTP_X_PAYSTACK_SIGNATURE=sig)
        self.assertEqual(r.status_code, 200)

    def test_demo_product_cannot_be_bought(self):
        r = self.client.post("/api/store/checkout/", self.checkout_payload(items=[{"sku": "DEMO-1", "quantity": 1}]),
                             format="json")
        self.assertEqual(r.status_code, 400)

    def test_tracking_needs_matching_email(self):
        with mock.patch("apps.storefront.paystack.requests.post", return_value=self._init_mock()):
            ref = self.client.post("/api/store/checkout/", self.checkout_payload(), format="json").json()["order_reference"]
        self.assertEqual(self.client.post("/api/store/track/", {"reference": ref, "email": "x@y.com"}).status_code, 404)
        r = self.client.post("/api/store/track/", {"reference": ref, "email": "JANE@example.com"})
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("email", json.dumps(r.json()))


@override_settings(PAYSTACK_SECRET_KEY="")
class CheckoutDisabledTests(StoreBase):
    def test_checkout_unavailable_without_payment_provider(self):
        r = self.client.post("/api/store/checkout/", self.checkout_payload(), format="json")
        self.assertEqual(r.status_code, 503)
        self.assertFalse(Order.objects.exists())


class ModuleTests(APITestCase):
    def setUp(self):
        self.store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        self.a = Client.objects.create(code="CL-A", business_name="Alpha")
        self.admin = User.objects.create_user("admin", "ad@x.test", "pw-long-enough-1", role=Role.ADMIN)
        self.agent = User.objects.create_user("agent", "ag@x.test", "pw-long-enough-1", role=Role.SUPPORT_AGENT)
        self.owner = User.objects.create_user("own", "o@x.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=self.a)
        self.a.assigned_staff.add(self.agent)

    def test_public_enquiry_and_honeypot(self):
        payload = {"name": "Sam", "email": "sam@co.uk", "service_interest": "shopify",
                   "message": "We need help running our Shopify store.", "consent": True}
        self.assertEqual(self.client.post("/api/public/enquiries/", payload, format="json").status_code, 201)
        self.client.post("/api/public/enquiries/", {**payload, "website": "spam.biz"}, format="json")
        self.assertEqual(list(Enquiry.objects.values_list("status", flat=True).order_by("id")), ["new", "spam"])
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/enquiries/").status_code, 403)

    def test_internal_ticket_notes_hidden_from_client(self):
        self.client.force_authenticate(self.owner)
        t = self.client.post("/api/tickets/", {"subject": "Sync issue", "category": "technical",
                                               "body": "Orders missing"}, format="json").json()
        self.client.force_authenticate(self.agent)
        self.client.post(f"/api/tickets/{t['id']}/reply/", {"body": "Check token", "is_internal": True}, format="json")
        self.client.post(f"/api/tickets/{t['id']}/reply/", {"body": "Looking into it"}, format="json")
        self.client.force_authenticate(self.owner)
        msgs = [m["body"] for m in self.client.get(f"/api/tickets/{t['id']}/").json()["messages"]]
        self.assertEqual(msgs, ["Orders missing", "Looking into it"])
        self.assertEqual(Ticket.objects.get().status, "pending")

    def test_store_contact_creates_ticket(self):
        r = self.client.post("/api/public/store-contact/", {"name": "Jo", "email": "jo@x.com", "category": "return",
                                                            "message": "I would like to return my item"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Ticket.objects.get().priority, "high")

    def test_finance_summary_by_currency(self):
        o = Order.objects.create(client=self.a, status=OrderStatus.PAID, total=Decimal("100"), currency="USD")
        o.items.create(title="x", quantity=1, unit_price=Decimal("100"), unit_cost=Decimal("40"))
        Expense.objects.create(client=self.a, date=o.placed_at.date(), category="advertising", description="Ads",
                               amount=Decimal("10"), currency="USD")
        self.client.force_authenticate(self.owner)
        row = self.client.get("/api/finance/summary/").json()["by_currency"][0]
        self.assertEqual((Decimal(row["gross_profit"]), Decimal(row["net_after_expenses"])), (Decimal("60"), Decimal("50")))

    def test_select_quotation(self):
        sup1 = Supplier.objects.create(client=self.a, name="S1")
        sup2 = Supplier.objects.create(client=self.a, name="S2")
        req = SourcingRequest.objects.create(client=self.a, title="500 organisers", target_quantity=500)
        q1 = Quotation.objects.create(client=self.a, request=req, supplier=sup1, unit_price=Decimal("2.10"),
                                      shipping_estimate=Decimal("150"))
        Quotation.objects.create(client=self.a, request=req, supplier=sup2, unit_price=Decimal("2.40"))
        self.assertEqual(q1.landed_unit_cost, Decimal("2.40"))
        self.client.force_authenticate(self.owner)
        r = self.client.post(f"/api/quotations/{q1.pk}/select/")
        self.assertEqual(r.json()["status"], "approved")
        self.assertEqual(list(Quotation.objects.filter(is_selected=True)), [q1])

    @override_settings(MARKETPLACES={**__import__("django.conf").conf.settings.MARKETPLACES,
                                     "shopify": {"api_key": "k", "api_secret": "shh", "api_version": "2025-01",
                                                 "scopes": "read_orders"}})
    def test_shopify_hmac_and_shop_validation(self):
        params = {"code": "abc", "shop": "demo.myshopify.com", "state": "s", "timestamp": "1"}
        msg = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
        params["hmac"] = hmac.new(b"shh", msg.encode(), hashlib.sha256).hexdigest()
        self.assertTrue(ShopifyAdapter.valid_callback_hmac(params))
        self.assertFalse(ShopifyAdapter.valid_callback_hmac({**params, "shop": "evil.myshopify.com"}))
        self.assertEqual(normalise_shop("https://Demo.myshopify.com/admin"), "demo.myshopify.com")
        with self.assertRaises(Exception):
            normalise_shop("https://evil.com")

    def test_health(self):
        self.assertEqual(self.client.get("/api/health/").json()["status"], "ok")
