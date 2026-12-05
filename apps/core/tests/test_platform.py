import json
from decimal import Decimal
from unittest import mock

from django.db import connection as db_connection
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import Role, User
from apps.clients.models import Client
from apps.connect.models import MarketplaceConnection, OAuthState
from apps.connect.services import sync_orders
from apps.core.models import AuditLog
from apps.orders.models import Order, OrderStatus
from apps.products.models import Product, SupplierOffer
from apps.suppliers.models import Supplier


class Base(APITestCase):
    def setUp(self):
        self.internal = Client.objects.create(code="BZ-INTERNAL", business_name="Bizzangu Store", is_internal=True)
        self.a = Client.objects.create(code="CL-A", business_name="Alpha Ltd", country="US", status="active")
        self.b = Client.objects.create(code="CL-B", business_name="Beta Ltd", country="GB", status="active")
        self.admin = User.objects.create_user("admin", "admin@bz.test", "pw-long-enough-1", role=Role.ADMIN)
        self.owner_a = User.objects.create_user("owner_a", "a@a.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=self.a)
        self.owner_b = User.objects.create_user("owner_b", "b@b.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=self.b)
        self.officer = User.objects.create_user("officer", "o@bz.test", "pw-long-enough-1", role=Role.ORDER_OFFICER)
        self.a.assigned_staff.add(self.officer)

    def make_order(self, client, **kw):
        return Order.objects.create(client=client, total=Decimal("20"), **kw)


class TenantIsolationTests(Base):
    def test_client_sees_only_own_orders(self):
        oa = self.make_order(self.a)
        ob = self.make_order(self.b)
        self.client.force_authenticate(self.owner_a)
        refs = [o["reference"] for o in self.client.get("/api/orders/").json()["results"]]
        self.assertIn(oa.reference, refs)
        self.assertNotIn(ob.reference, refs)
        self.assertEqual(self.client.get(f"/api/orders/{ob.pk}/").status_code, 404)

    def test_assigned_staff_sees_assigned_and_internal_only(self):
        self.make_order(self.a); self.make_order(self.b); self.make_order(self.internal)
        self.client.force_authenticate(self.officer)
        clients = {o["client"] for o in self.client.get("/api/orders/").json()["results"]}
        self.assertEqual(clients, {self.a.pk, self.internal.pk})

    def test_cannot_create_record_for_other_client(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/products/", {"client": self.b.pk, "sku": "X1", "name": "Intrusion"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Product.objects.filter(sku="X1").exists())

    def test_client_owner_creates_product_without_naming_client(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/products/", {"sku": "A1", "name": "Alpha thing"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(Product.objects.get(sku="A1").client, self.a)

    def test_cannot_attach_other_clients_supplier(self):
        sup_b = Supplier.objects.create(client=self.b, name="Beta supplier")
        p = Product.objects.create(client=self.a, sku="A2", name="x")
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/supplier-offers/", {"product": p.pk, "supplier": sup_b.pk, "purchase_cost": "3"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_client_cannot_see_other_connections(self):
        MarketplaceConnection.objects.create(client=self.b, platform="ebay", display_name="Beta eBay", access_token="secret")
        self.client.force_authenticate(self.owner_a)
        self.assertEqual(self.client.get("/api/connect/connections/").json()["results"], [])

    def test_role_without_write_permission_is_blocked(self):
        analyst = User.objects.create_user("an", "an@bz.test", "pw-long-enough-1", role=Role.DATA_ANALYST)
        self.client.force_authenticate(analyst)
        r = self.client.post("/api/suppliers/", {"client": self.internal.pk, "name": "S"}, format="json")
        self.assertEqual(r.status_code, 403)


class OrderLifecycleTests(Base):
    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.officer)
        self.order = self.make_order(self.a)

    def post(self, status, **extra):
        return self.client.post(f"/api/orders/{self.order.pk}/transition/", {"status": status, **extra}, format="json")

    def test_paid_requires_payment_verification(self):
        self.assertEqual(self.post("paid").status_code, 400)
        r = self.post("paid", payment_reference="MPESA-XYZ", payment_source="manual")
        self.assertEqual(r.status_code, 200, r.content)
        self.order.refresh_from_db()
        self.assertEqual(self.order.payment_verified_by, self.officer)

    def test_invalid_jump_rejected_and_history_kept(self):
        self.assertEqual(self.post("delivered").status_code, 400)
        self.post("paid", payment_reference="R1", payment_source="manual")
        self.post("processing")
        hist = list(self.order.status_history.values_list("from_status", "to_status"))
        self.assertEqual(hist, [("pending", "paid"), ("paid", "processing")])

    def test_paid_order_cannot_be_cancelled_only_refunded(self):
        self.post("paid", payment_reference="R1", payment_source="manual")
        self.assertEqual(self.post("cancelled").status_code, 400)
        self.assertEqual(self.post("refund_pending").status_code, 200)
        self.assertEqual(self.post("refunded").status_code, 200)
        self.order.refresh_from_db()
        self.assertEqual(self.order.refunded_amount, self.order.total)

    def test_demo_payment_rejected_on_real_order(self):
        self.assertEqual(self.post("paid", payment_reference="x", payment_source="demo").status_code, 400)

    def test_status_not_editable_by_patch(self):
        self.client.patch(f"/api/orders/{self.order.pk}/", {"status": "delivered"}, format="json")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, OrderStatus.PENDING)

    def test_transition_is_audited(self):
        self.post("paid", payment_reference="R1", payment_source="manual")
        self.assertTrue(AuditLog.objects.filter(action="order.status", object_id=str(self.order.pk)).exists())

    def test_manual_order_creation_uses_supplier_costs(self):
        sup = Supplier.objects.create(client=self.a, name="S")
        p = Product.objects.create(client=self.a, sku="A9", name="Thing", selling_price=Decimal("15"))
        offer = SupplierOffer.objects.create(client=self.a, product=p, supplier=sup, purchase_cost=Decimal("5"),
                                             shipping_cost=Decimal("2"), is_primary=True)
        r = self.client.post("/api/orders/", {"client": self.a.pk, "items": [
            {"product": p.pk, "supplier_offer": offer.pk, "title": "Thing", "quantity": 2, "unit_price": "15"}]},
            format="json")
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertEqual(Decimal(body["total"]), Decimal("30"))
        self.assertEqual(Decimal(body["gross_contribution"]), Decimal("16"))
        self.assertEqual(body["status_history"][0]["to_status"], "pending")


class CredentialTests(Base):
    def test_tokens_encrypted_at_rest_and_never_returned(self):
        conn = MarketplaceConnection.objects.create(client=self.a, platform="ebay", display_name="A eBay",
                                                    access_token="plain-access-token", refresh_token="plain-refresh")
        with db_connection.cursor() as cur:
            cur.execute("SELECT access_token, refresh_token FROM connect_marketplaceconnection WHERE id=%s", [conn.pk])
            raw_access, raw_refresh = cur.fetchone()
        self.assertNotIn("plain", raw_access + raw_refresh)
        conn.refresh_from_db()
        self.assertEqual(conn.access_token, "plain-access-token")
        self.client.force_authenticate(self.owner_a)
        body = json.dumps(self.client.get(f"/api/connect/connections/{conn.pk}/").json())
        self.assertNotIn("plain-access-token", body)
        self.assertNotIn("access_token", body)

    def test_disconnect_wipes_credentials(self):
        conn = MarketplaceConnection.objects.create(client=self.a, platform="ebay", display_name="A eBay",
                                                    access_token="t", refresh_token="r")
        self.client.force_authenticate(self.owner_a)
        self.client.post(f"/api/connect/connections/{conn.pk}/disconnect/")
        conn.refresh_from_db()
        self.assertEqual((conn.access_token, conn.refresh_token, conn.status), ("", "", "disconnected"))


class ConnectFlowTests(Base):
    def test_demo_connection_and_idempotent_sync(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/connect/start/", {"platform": "demo"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        conn = MarketplaceConnection.objects.get(pk=r.json()["connection"]["id"])
        self.assertEqual(conn.client, self.a)
        run = self.client.post(f"/api/connect/connections/{conn.pk}/sync/", {"kind": "orders"}, format="json").json()
        self.assertEqual(run["status"], "success")
        self.assertEqual(run["created_count"], 8)
        # Lines with no catalogue match are flagged for staff, not silently costed at zero.
        self.assertTrue(conn.errors.filter(message__contains="No catalogue product").exists())
        conn.orders_synced_until = None
        conn.save()
        run2 = sync_orders(conn)
        self.assertEqual(run2.created_count, 0)
        self.assertEqual(Order.objects.filter(client=self.a).count(), 8)
        self.assertTrue(all(o.is_demo and o.payment_source == "demo" for o in Order.objects.filter(client=self.a)))

    def test_owner_cannot_connect_for_other_client(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/connect/start/", {"platform": "demo", "client": self.b.pk}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_unavailable_platform_explains_why(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/connect/start/", {"platform": "aliexpress"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("approval", r.json()["detail"])

    @override_settings(MARKETPLACES={**__import__("django.conf").conf.settings.MARKETPLACES,
                                     "ebay": {"environment": "sandbox", "client_id": "cid", "client_secret": "cs",
                                              "ru_name": "Biz-RuName", "scopes": ["s1"], "verification_token": "v"}})
    def test_ebay_oauth_state_is_single_use_and_user_bound(self):
        self.client.force_authenticate(self.owner_a)
        r = self.client.post("/api/connect/start/", {"platform": "ebay"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("auth.sandbox.ebay.com/oauth2/authorize", r.json()["authorization_url"])
        state = OAuthState.objects.get().state

        token_resp = mock.Mock(status_code=200, ok=True)
        token_resp.json.return_value = {"access_token": "AT", "refresh_token": "RT", "expires_in": 7200,
                                        "refresh_token_expires_in": 47304000}
        who = mock.Mock(ok=True)
        who.json.return_value = {"userId": "ebay-user-1", "username": "alpha_store"}

        # A different user cannot complete someone else's authorisation.
        self.client.force_login(self.owner_b)
        with mock.patch("apps.connect.adapters.ebay.requests.post", return_value=token_resp), \
             mock.patch("apps.connect.adapters.ebay.requests.get", return_value=who):
            r = self.client.get(f"/api/connect/callback/ebay/?code=abc&state={state}")
        self.assertIn("result=error", r["Location"])
        self.assertFalse(MarketplaceConnection.objects.exists())

        self.client.force_login(self.owner_a)
        with mock.patch("apps.connect.adapters.ebay.requests.post", return_value=token_resp), \
             mock.patch("apps.connect.adapters.ebay.requests.get", return_value=who):
            r = self.client.get(f"/api/connect/callback/ebay/?code=abc&state={state}")
            self.assertIn("result=success", r["Location"])
            r = self.client.get(f"/api/connect/callback/ebay/?code=abc&state={state}")
            self.assertIn("result=error", r["Location"])  # replay rejected
        conn = MarketplaceConnection.objects.get()
        self.assertEqual((conn.client, conn.external_account_id, conn.access_token), (self.a, "ebay-user-1", "AT"))

    def test_ebay_challenge_response(self):
        import hashlib

        with override_settings(PLATFORM_BASE_URL="https://app.bizzangu.test"):
            r = self.client.get("/api/connect/webhooks/ebay/?challenge_code=abc")
        expected = hashlib.sha256(b"abc" + b"" + b"https://app.bizzangu.test/api/connect/webhooks/ebay/").hexdigest()
        self.assertEqual(r.json()["challengeResponse"], expected)


class DashboardTests(Base):
    def test_demo_excluded_by_default_and_currencies_separate(self):
        self.make_order(self.a, status=OrderStatus.PAID, currency="USD")
        self.make_order(self.a, status=OrderStatus.PAID, currency="GBP")
        self.make_order(self.a, status=OrderStatus.PAID, currency="USD", is_demo=True)
        self.client.force_authenticate(self.owner_a)
        d = self.client.get("/api/dashboard/").json()
        self.assertEqual(d["orders"]["total"], 2)
        self.assertEqual(d["demo_records_available"]["orders"], 1)
        self.assertEqual({r["currency"] for r in d["revenue_by_currency"]}, {"USD", "GBP"})
        self.assertIsNone(d["client_contracts"])
        d2 = self.client.get("/api/dashboard/?include_demo=1").json()
        self.assertEqual(d2["orders"]["total"], 3)
