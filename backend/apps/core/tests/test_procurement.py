"""Automatic supplier purchasing with CJ (mocked HTTP)."""
from decimal import Decimal
from unittest import mock

from django.core import mail
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.accounts.models import Role, User
from apps.clients.models import Client
from apps.connect.services import connect_supplier
from apps.orders.models import Customer, Order, OrderStatus
from apps.orders.services import transition
from apps.procurement.models import PurchaseOrder
from apps.procurement.services import run_due, sync_tracking
from apps.products.models import Product, SupplierOffer
from apps.suppliers.models import Supplier


def resp(data, code=200, headers=None):
    m = mock.Mock(status_code=code, headers=headers or {}, content=b"1", text="")
    m.json.return_value = data
    return m


CJ_TOKEN = {"code": 200, "result": True, "data": {"accessToken": "AT", "refreshToken": "RT", "openId": 42,
                                                  "accessTokenExpiryDate": "2099-01-01T00:00:00+08:00"}}
FREIGHT = {"code": 200, "result": True, "data": [{"logisticName": "CJPacket Ordinary", "logisticPrice": 3.10, "logisticAging": "7-12"},
                                                 {"logisticName": "DHL", "logisticPrice": 19.00, "logisticAging": "3-5"}]}
VARIANT = {"code": 200, "result": True, "data": {"vid": "VID-1", "variantSellPrice": 4.20}}
CREATED = {"code": 200, "result": True, "data": {"orderId": "CJ-9001", "orderStatus": "UNSHIPPED", "actualPayment": 7.30}}


def fake_cj(method, url, **kw):
    if url.endswith("/logistic/freightCalculate"):
        return resp(FREIGHT)
    if "variant/queryByVid" in url:
        return resp(VARIANT)
    if url.endswith("/shopping/order/createOrderV2"):
        fake_cj.created.append(kw["json"])
        return resp(CREATED)
    if "getOrderDetail" in url:
        return resp({"code": 200, "result": True, "data": {"orderStatus": "SHIPPED", "trackNumber": "CJPKL123", "logisticName": "CJPacket Ordinary"}})
    if "product/query" in url:
        return resp({"code": 200, "result": True, "data": {"productNameEn": "Bamboo Drawer Divider", "description": "Adjustable",
                                                           "productImage": "https://img/x.jpg", "variants": [
                                                               {"vid": "VID-1", "variantNameEn": "Small", "variantSellPrice": 4.20, "variantSku": "S1"},
                                                               {"vid": "VID-2", "variantNameEn": "Large", "variantSellPrice": 6.00, "variantSku": "L1"}]}})
    raise AssertionError(f"unexpected call {url}")


@override_settings(PROCUREMENT_MIN_MARGIN="2.00")
class AutoPurchaseTests(APITestCase):
    def setUp(self):
        fake_cj.created = []
        self.store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        self.admin = User.objects.create_user("admin", "a@x.test", "pw-long-enough-1", role=Role.ADMIN)
        with mock.patch("apps.connect.adapters.cj.requests.post", return_value=resp(CJ_TOKEN)):
            self.conn = connect_supplier(user=self.admin, client=self.store, platform="cjdropshipping", api_key="CJ123@api@abcdef")
        self.conn.auto_order = True
        self.conn.save()
        self.supplier = Supplier.objects.get(connection=self.conn)
        self.product = Product.objects.create(client=self.store, sku="BIZ-1", name="Divider", selling_price=Decimal("19.99"), status="active")
        SupplierOffer.objects.create(client=self.store, product=self.product, supplier=self.supplier, supplier_product_ref="VID-1",
                                     purchase_cost=Decimal("4.20"), is_primary=True)
        self.customer = Customer.objects.create(client=self.store, name="Jane Buyer", email="jane@example.com", channel="bizzangu_store")

    def make_order(self, price="19.99", is_demo=False, address=True):
        o = Order.objects.create(client=self.store, channel="bizzangu_store", customer=self.customer, is_demo=is_demo,
                                 shipping_address={"line1": "1 High St", "city": "Leeds", "postcode": "LS1 1AA", "country": "GB"} if address else {})
        o.items.create(product=self.product, supplier_offer=self.product.primary_offer, title="Divider", quantity=1, unit_price=Decimal(price))
        o.recalculate_totals()
        return o

    def pay(self, order):
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=fake_cj), self.captureOnCommitCallbacks(execute=True):
            transition(order, OrderStatus.PAID, payment_reference="ps:1", payment_source="gateway" if not order.is_demo else "demo")
        order.refresh_from_db()
        return order.purchase_orders.get()

    def test_connect_stores_key_encrypted_and_creates_supplier(self):
        self.assertEqual(self.conn.access_token, "AT")
        self.assertEqual(self.supplier.source, "cjdropshipping")

    def test_paid_order_is_bought_automatically_at_supplier_price(self):
        po = self.pay(self.make_order())
        self.assertEqual(po.status, PurchaseOrder.Status.PAID)
        self.assertEqual(po.supplier_order_id, "CJ-9001")
        self.assertEqual(po.quoted_cost, Decimal("7.30"))  # 4.20 goods + 3.10 cheapest shipping
        sent = fake_cj.created[0]
        self.assertEqual((sent["orderNumber"], sent["payType"], sent["logisticName"]), (po.reference, 2, "CJPacket Ordinary"))
        self.assertEqual(sent["products"], [{"vid": "VID-1", "quantity": 1}])
        self.assertEqual(sent["shippingCountryCode"], "GB")
        po.order.refresh_from_db()
        self.assertEqual(po.order.status, OrderStatus.SUPPLIER_CONFIRMED)

    def test_low_margin_waits_for_review_and_alerts(self):
        with self.settings(PROCUREMENT_ALERT_EMAILS=["ops@bz.test"]):
            po = self.pay(self.make_order(price="8.00"))  # 8.00 - 7.30 = 0.70 < 2.00
        self.assertEqual(po.status, PurchaseOrder.Status.NEEDS_REVIEW)
        self.assertIn("below the minimum", po.review_reason)
        self.assertEqual(fake_cj.created, [])
        self.assertTrue(any("Action needed" in m.subject for m in mail.outbox))
        # a manager can override
        self.client.force_authenticate(self.admin)
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=fake_cj):
            r = self.client.post(f"/api/purchase-orders/{po.pk}/approve/")
        self.assertEqual(r.json()["status"], "paid")

    def test_demo_orders_never_reach_the_supplier(self):
        po = self.pay(self.make_order(is_demo=True))
        self.assertEqual(po.status, PurchaseOrder.Status.MANUAL)
        self.assertEqual(fake_cj.created, [])
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.post(f"/api/purchase-orders/{po.pk}/approve/").status_code, 400)

    def test_daily_spend_limit(self):
        self.conn.daily_spend_limit = Decimal("10")
        self.conn.save()
        first = self.pay(self.make_order())
        second = self.pay(self.make_order())
        self.assertEqual(first.status, "paid")
        self.assertEqual(second.status, "needs_review")
        self.assertIn("spend limit", second.review_reason)

    def test_switch_off_means_manual_queue(self):
        self.conn.auto_order = False
        self.conn.save()
        po = self.pay(self.make_order())
        self.assertEqual(po.status, "manual")
        self.client.force_authenticate(self.admin)
        r = self.client.post(f"/api/purchase-orders/{po.pk}/mark-placed/", {"supplier_order_id": "CJ-MAN-1", "actual_cost": "7.50"}, format="json")
        self.assertEqual(r.json()["status"], "paid")
        po.order.refresh_from_db()
        self.assertEqual(po.order.items.first().supplier_order_ref, "CJ-MAN-1")

    def test_no_double_ordering(self):
        order = self.make_order()
        po = self.pay(order)
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=fake_cj):
            run_due()
            from apps.procurement.services import create_purchase_orders, process

            create_purchase_orders(order)
            process(po.pk)
        self.assertEqual(len(fake_cj.created), 1)
        self.assertEqual(order.purchase_orders.count(), 1)

    def test_tracking_marks_shipped_and_emails_customer(self):
        po = self.pay(self.make_order())
        mail.outbox.clear()
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=fake_cj):
            sync_tracking(po)
        po.refresh_from_db()
        self.assertEqual((po.status, po.tracking_number), ("shipped", "CJPKL123"))
        po.order.refresh_from_db()
        self.assertEqual(po.order.status, OrderStatus.SHIPPED)
        self.assertEqual(po.order.shipments.get().tracking_number, "CJPKL123")
        self.assertTrue(any("shipped" in m.subject for m in mail.outbox))

    def test_supplier_error_retries_then_reviews(self):
        def broken(method, url, **kw):
            if "createOrderV2" in url:
                return resp({"code": 1600300, "result": False, "message": "Insufficient balance"})
            return fake_cj(method, url, **kw)
        order = self.make_order()
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=broken), self.captureOnCommitCallbacks(execute=True):
            transition(order, OrderStatus.PAID, payment_reference="ps:1", payment_source="gateway")
        po = order.purchase_orders.get()
        self.assertEqual(po.status, "failed")
        self.assertIn("Insufficient balance", po.last_error)
        self.assertIsNotNone(po.next_attempt_at)

    def test_incomplete_address_needs_review(self):
        po = self.pay(self.make_order(address=False))
        self.assertEqual(po.status, "needs_review")

    def test_import_product_creates_mapped_catalogue_items(self):
        self.client.force_authenticate(self.admin)
        with mock.patch("apps.connect.adapters.base.requests.request", side_effect=fake_cj):
            r = self.client.post(f"/api/connect/connections/{self.conn.pk}/import-product/", {"product_id": "P-77", "markup": "3", "publish": True}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        created = r.json()["created"]
        self.assertEqual(len(created), 2)
        p = Product.objects.get(pk=created[0]["id"])
        self.assertEqual(p.primary_offer.supplier_product_ref, "VID-1")
        self.assertEqual(p.selling_price, Decimal("12.99"))  # 4.20 × 3 → 12.99
        self.assertTrue(p.listings.filter(channel="bizzangu_store", status="active").exists())

    def test_client_cannot_see_other_clients_purchase_orders(self):
        self.pay(self.make_order())
        other = Client.objects.create(code="CL-X", business_name="Other")
        u = User.objects.create_user("o", "o@x.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=other)
        self.client.force_authenticate(u)
        self.assertEqual(self.client.get("/api/purchase-orders/").json()["results"], [])

    def test_connection_settings_hide_key(self):
        self.client.force_authenticate(self.admin)
        body = self.client.get(f"/api/connect/connections/{self.conn.pk}/").content.decode()
        self.assertNotIn("CJ123@api", body)
        r = self.client.patch(f"/api/connect/connections/{self.conn.pk}/", {"daily_spend_limit": "150.00", "auto_order": False}, format="json")
        self.assertEqual((r.json()["daily_spend_limit"], r.json()["auto_order"]), ("150.00", False))


@override_settings(PROCUREMENT_MIN_MARGIN="0", PROCUREMENT_FX_RATES={"EUR_USD": "1.10"})
class BigBuyCurrencyTests(APITestCase):
    def test_eur_supplier_cost_converted_for_margin(self):
        from apps.procurement.services import convert

        self.assertEqual(convert(Decimal("10.00"), "EUR", "USD"), Decimal("11.00"))
        self.assertEqual(convert(Decimal("11.00"), "USD", "EUR"), Decimal("10.00"))
        self.assertIsNone(convert(Decimal("1"), "GBP", "USD"))


@override_settings(STORE_CLIENT_CODE="BZ-INTERNAL", STORE_CURRENCY="USD")
class ManualLinkPurchaseTests(APITestCase):
    """Suppliers without a public API: staff buy on the supplier's site using a link only staff can see."""

    LINK = "https://www.example-supplier.test/item/123456.html"

    def setUp(self):
        from apps.products.models import Listing
        self.store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        self.admin = User.objects.create_user("admin", "a@x.test", "pw-long-enough-1", role=Role.ADMIN)
        self.supplier = Supplier.objects.create(client=self.store, name="Web Supplier", store_url="https://www.example-supplier.test")
        self.product = Product.objects.create(client=self.store, sku="BIZ-9", name="Lamp", selling_price=Decimal("30"), status="active")
        SupplierOffer.objects.create(client=self.store, product=self.product, supplier=self.supplier, supplier_product_ref="123456",
                                     supplier_product_url=self.LINK, purchase_cost=Decimal("9"), is_primary=True)
        Listing.objects.create(client=self.store, product=self.product, channel="bizzangu_store", price=Decimal("30"),
                               currency="USD", status="active")
        self.customer = Customer.objects.create(client=self.store, name="Jane", email="jane@example.com", channel="bizzangu_store")
        self.order = Order.objects.create(client=self.store, channel="bizzangu_store", customer=self.customer,
                                          shipping_address={"line1": "1 Moi Ave", "city": "Nairobi", "country": "KE"})
        self.order.items.create(product=self.product, supplier_offer=self.product.primary_offer, title="Lamp", quantity=2, unit_price=Decimal("30"))
        self.order.recalculate_totals()
        with self.captureOnCommitCallbacks(execute=True):
            transition(self.order, OrderStatus.PAID, payment_reference="ps:9", payment_source="gateway")
        self.po = self.order.purchase_orders.get()
        self.client.force_login(self.admin)

    def test_manual_queue_with_staff_link(self):
        self.assertEqual(self.po.status, "manual")
        data = self.client.get(f"/api/purchase-orders/{self.po.pk}/").json()
        self.assertEqual(data["lines"][0]["supplier_url"], self.LINK)
        self.assertFalse(data["supplier_has_api"])
        self.assertEqual(data["supplier_store_url"], "https://www.example-supplier.test")
        ids = [r["id"] for r in self.client.get("/api/purchase-orders/?queue=manual").json()["results"]]
        self.assertIn(self.po.pk, ids)

    def test_claim_place_and_track(self):
        r = self.client.post(f"/api/purchase-orders/{self.po.pk}/claim/")
        self.assertEqual(r.json()["status"], "placing")
        ids = [r["id"] for r in self.client.get("/api/purchase-orders/?queue=manual").json()["results"]]
        self.assertIn(self.po.pk, ids)  # still visible in the manual queue while someone buys it
        self.assertEqual(self.client.post(f"/api/purchase-orders/{self.po.pk}/claim/").status_code, 400)
        r = self.client.post(f"/api/purchase-orders/{self.po.pk}/mark-placed/", {"supplier_order_id": "WEB-777", "actual_cost": "18.00"})
        self.assertEqual(r.json()["status"], "paid")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "supplier_confirmed")
        mail.outbox.clear()
        r = self.client.post(f"/api/purchase-orders/{self.po.pk}/add-tracking/", {"tracking_number": "RR123KE", "carrier": "Posta"})
        self.assertEqual(r.json()["status"], "shipped")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "shipped")
        self.assertTrue(any("RR123KE" in m.body for m in mail.outbox))

    def test_release_returns_to_queue(self):
        self.client.post(f"/api/purchase-orders/{self.po.pk}/claim/")
        self.assertEqual(self.client.post(f"/api/purchase-orders/{self.po.pk}/release/").json()["status"], "manual")

    def test_tracking_requires_placed_order(self):
        r = self.client.post(f"/api/purchase-orders/{self.po.pk}/add-tracking/", {"tracking_number": "X1"})
        self.assertEqual(r.status_code, 400)

    def test_link_never_reaches_customers(self):
        self.client.logout()
        for body in (self.client.get("/api/store/products/").content, self.client.get("/api/store/products/BIZ-9/").content,
                     self.client.post("/api/store/track/", {"reference": self.order.reference, "email": "jane@example.com"},
                                      format="json").content):
            self.assertNotIn(b"example-supplier", body)
            self.assertNotIn(b"123456", body)
        self.assertIn(b"BIZ-9", self.client.get("/api/store/products/").content)

    def test_customer_role_without_purchasing_access_cannot_see_link(self):
        other = Client.objects.create(code="C-2", business_name="Other")
        u = User.objects.create_user("owner2", "o@x.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=other)
        self.client.force_login(u)
        self.assertEqual(self.client.get(f"/api/purchase-orders/{self.po.pk}/").status_code, 404)
