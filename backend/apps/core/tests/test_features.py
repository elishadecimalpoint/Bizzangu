"""Tests for two-factor login, password reset, shopper accounts, discounts, tax,
shipping zones, stock, reviews, invoices, exports and charts."""
import io
import re
from decimal import Decimal
from unittest import mock

import pyotp
from django.core import mail
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient, APITestCase

from apps.accounts.models import Role, User
from apps.clients.models import Client
from apps.finance.models import Invoice, InvoiceLine
from apps.orders.models import Order, OrderStatus
from apps.products.models import Listing, Product, SupplierOffer
from apps.storefront.models import DiscountCode, Review, ShippingZone, TaxRate
from apps.storefront.services import after_paid
from apps.suppliers.models import Supplier


class TwoFactorAndResetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("staff", "staff@bz.test", "Strong-pass-123!", role=Role.ADMIN)

    def login(self, client=None, password="Strong-pass-123!"):
        return (client or self.client).post("/api/auth/login/", {"username": "staff", "password": password}, format="json")

    def enable_2fa(self):
        self.client.force_login(self.user)
        secret = self.client.post("/api/auth/2fa/setup/").json()["secret"]
        r = self.client.post("/api/auth/2fa/enable/", {"code": pyotp.TOTP(secret).now()}, format="json")
        self.client.logout()
        return secret, r.json()["recovery_codes"]

    def test_setup_requires_valid_code_and_returns_qr(self):
        self.client.force_login(self.user)
        r = self.client.post("/api/auth/2fa/setup/").json()
        self.assertTrue(r["qr"].startswith("data:image/svg+xml;base64,"))
        self.assertEqual(self.client.post("/api/auth/2fa/enable/", {"code": "000000"}, format="json").status_code, 400)

    def test_login_needs_second_step(self):
        secret, _ = self.enable_2fa()
        r = self.login()
        self.assertEqual(r.json(), {"two_factor_required": True})
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 403)  # not signed in yet
        self.assertEqual(self.client.post("/api/auth/login/verify/", {"code": "123456"}, format="json").status_code, 400)
        r = self.client.post("/api/auth/login/verify/", {"code": pyotp.TOTP(secret).now()}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(self.client.get("/api/auth/me/").json()["totp_enabled"])

    def test_recovery_code_works_once(self):
        _, codes = self.enable_2fa()
        self.login()
        self.assertEqual(self.client.post("/api/auth/login/verify/", {"code": codes[0]}, format="json").status_code, 200)
        self.client.logout()
        self.login()
        self.assertEqual(self.client.post("/api/auth/login/verify/", {"code": codes[0]}, format="json").status_code, 400)

    def test_password_only_session_is_rejected_when_2fa_on(self):
        """e.g. someone signing in through the Django admin form."""
        self.enable_2fa()
        c = APIClient()
        c.login(username="staff", password="Strong-pass-123!")  # bypasses our 2FA view
        r = c.get("/api/orders/")
        self.assertEqual(r.status_code, 401)
        r = c.get("/admin/")
        self.assertEqual(r.status_code, 302)

    def test_password_reset_flow(self):
        r = self.client.post("/api/auth/password-reset/", {"email": "nobody@x.test"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(mail.outbox), 0)
        self.client.post("/api/auth/password-reset/", {"email": "STAFF@bz.test"}, format="json")
        link = re.search(r"uid=(\S+)&token=(\S+)", mail.outbox[0].body)
        uid, token = link.group(1), link.group(2)
        self.assertEqual(self.client.post("/api/auth/password-reset/confirm/", {"uid": uid, "token": token, "password": "short"},
                                          format="json").status_code, 400)
        r = self.client.post("/api/auth/password-reset/confirm/", {"uid": uid, "token": token, "password": "Brand-new-pass-456!"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.login(password="Brand-new-pass-456!").status_code, 200)
        # link can't be reused
        self.assertEqual(self.client.post("/api/auth/password-reset/confirm/", {"uid": uid, "token": token, "password": "Another-pass-789!"},
                                          format="json").status_code, 400)


class StoreSetup(APITestCase):
    def setUp(self):
        self.store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        sup = Supplier.objects.create(client=self.store, name="Sup")
        self.p = Product.objects.create(client=self.store, sku="BIZ-0001", name="Organiser", selling_price=Decimal("20"), status="active")
        SupplierOffer.objects.create(client=self.store, product=self.p, supplier=sup, purchase_cost=Decimal("5"), is_primary=True)
        self.listing = Listing.objects.create(client=self.store, product=self.p, channel="bizzangu_store", price=Decimal("20"), status="active",
                                              quantity=3, track_stock=True)
        self.c = APIClient(enforce_csrf_checks=True)

    def csrf(self):
        self.c.get("/api/auth/csrf/")
        return {"HTTP_X_CSRFTOKEN": self.c.cookies["csrftoken"].value}

    def quote(self, **kw):
        return self.client.post("/api/store/quote/", {"items": [{"sku": "BIZ-0001", "quantity": kw.pop("qty", 2)}], **kw}, format="json")


@override_settings(STORE_FLAT_SHIPPING="5.00", STORE_FREE_SHIPPING_OVER="0")
class PricingTests(StoreSetup):
    def test_zone_tax_and_percent_discount(self):
        ShippingZone.objects.create(client=self.store, name="UK", countries=["GB"], rate=Decimal("3.50"), delivery_estimate="5–8 days")
        ShippingZone.objects.create(client=self.store, name="World", countries=["*"], rate=Decimal("9.00"))
        TaxRate.objects.create(client=self.store, country="GB", rate=Decimal("20"))
        DiscountCode.objects.create(client=self.store, code="welcome10", kind="percent", value=Decimal("10"))
        q = self.quote(country="gb", discount_code="WELCOME10").json()
        # subtotal 40, discount 4, shipping 3.50, VAT 20% of (36 + 3.50) = 7.90 → total 47.40
        self.assertEqual((q["subtotal"], q["discount"], q["shipping"], q["tax"], q["total"]), ("40.00", "4.00", "3.50", "7.90", "47.40"))
        self.assertEqual(q["delivery_estimate"], "5–8 days")
        self.assertEqual(self.quote(country="US").json()["shipping"], "9.00")

    def test_invalid_and_exhausted_codes(self):
        DiscountCode.objects.create(client=self.store, code="ONCE", kind="fixed", value=Decimal("5"), max_uses=1, uses=1)
        DiscountCode.objects.create(client=self.store, code="BIG", kind="fixed", value=Decimal("5"), min_subtotal=Decimal("100"))
        self.assertIn("fully used", self.quote(discount_code="ONCE").json()["discount_error"])
        self.assertIn("Spend", self.quote(discount_code="BIG").json()["discount_error"])
        self.assertIn("isn't valid", self.quote(discount_code="NOPE").json()["discount_error"])

    def test_stock_limit_and_decrement(self):
        r = self.quote(qty=5)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Only 3", r.json()["detail"])
        o = Order.objects.create(client=self.store, total=Decimal("40"))
        o.items.create(title="x", quantity=2, unit_price=Decimal("20"), listing=self.listing, product=self.p)
        after_paid(o)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity, 1)


class ShopperTests(StoreSetup):
    def register(self):
        return self.c.post("/api/store/account/register/", {"name": "Jane Buyer", "email": "jane@example.com",
                                                             "password": "Shopper-pass-2026"}, format="json", **self.csrf())

    def test_register_requires_csrf_and_creates_session(self):
        r = self.c.post("/api/store/account/register/", {"name": "J", "email": "j@x.com", "password": "Shopper-pass-2026"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.register().status_code, 201)
        self.assertEqual(self.c.get("/api/store/account/me/").json()["email"], "jane@example.com")
        self.assertEqual(self.register().status_code, 400)  # duplicate

    def test_order_history_and_review_rules(self):
        self.register()
        shopper_customer = User  # placeholder to keep linters quiet
        from apps.storefront.models import ShopperAccount

        sh = ShopperAccount.objects.get()
        # Not purchased → can't review
        r = self.c.post("/api/store/products/BIZ-0001/reviews/", {"rating": 5, "body": "Great organiser, very sturdy."}, format="json", **self.csrf())
        self.assertEqual(r.status_code, 403)
        o = Order.objects.create(client=self.store, customer=sh.customer, channel="bizzangu_store", status=OrderStatus.DELIVERED, total=Decimal("20"))
        o.items.create(title="Organiser", quantity=1, unit_price=Decimal("20"), product=self.p)
        self.assertEqual(len(self.c.get("/api/store/account/orders/").json()), 1)
        r = self.c.post("/api/store/products/BIZ-0001/reviews/", {"rating": 5, "body": "Great organiser, very sturdy."}, format="json", **self.csrf())
        self.assertEqual(r.status_code, 201)
        # Pending reviews aren't public until approved
        self.assertEqual(self.client.get("/api/store/products/BIZ-0001/reviews/").json()["reviews"], [])
        Review.objects.update(status="approved")
        self.assertEqual(self.client.get("/api/store/products/BIZ-0001/").json()["rating"], 5.0)
        del shopper_customer

    def test_shopper_password_reset(self):
        self.register()
        self.c.post("/api/store/account/logout/", **self.csrf())
        self.c.post("/api/store/account/password-reset/", {"email": "jane@example.com"}, format="json", **self.csrf())
        token = re.search(r"token=(\S+)", mail.outbox[-1].body).group(1)
        r = self.c.post("/api/store/account/password-reset/confirm/", {"token": token, "password": "New-shopper-pass-1"}, format="json", **self.csrf())
        self.assertEqual(r.status_code, 200)
        r = self.c.post("/api/store/account/password-reset/confirm/", {"token": token, "password": "Other-shopper-pass-2"}, format="json", **self.csrf())
        self.assertEqual(r.status_code, 400)  # used link stops working

    def test_shopper_session_cannot_reach_operations_api(self):
        self.register()
        self.assertEqual(self.c.get("/api/orders/").status_code, 403)


class DashboardFeatureTests(APITestCase):
    def setUp(self):
        self.a = Client.objects.create(code="CL-A", business_name="Alpha", email="billing@alpha.test")
        self.b = Client.objects.create(code="CL-B", business_name="Beta")
        self.admin = User.objects.create_user("admin", "ad@x.test", "pw-long-enough-1", role=Role.ADMIN)
        self.owner = User.objects.create_user("own", "o@x.test", "pw-long-enough-1", role=Role.CLIENT_OWNER, client=self.a)
        self.inv = Invoice.objects.create(client=self.a, number="INV-2026-0001", issue_date="2026-12-01", due_date="2026-12-15", status="sent")
        InvoiceLine.objects.create(invoice=self.inv, description="Monthly management", unit_price=Decimal("750"))

    def test_invoice_pdf_and_public_link(self):
        self.client.force_authenticate(self.owner)
        r = self.client.get(f"/api/invoices/{self.inv.pk}/pdf/")
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/public/invoices/wrong-token/").status_code, 404)
        data = self.client.get(f"/api/public/invoices/{self.inv.public_token}/").json()
        self.assertEqual(data["total"], "750.00")

    @override_settings(PAYSTACK_SECRET_KEY="sk_test_x")
    def test_invoice_online_payment(self):
        init = mock.Mock(status_code=200, content=b"1")
        init.json.return_value = {"status": True, "data": {"authorization_url": "https://checkout.paystack.com/i"}}
        with mock.patch("apps.storefront.paystack.requests.post", return_value=init):
            ref = self.client.post(f"/api/public/invoices/{self.inv.public_token}/pay/").json()["reference"]
        ok = mock.Mock(status_code=200, content=b"1")
        ok.json.return_value = {"status": True, "data": {"status": "success", "amount": 75000, "currency": "USD"}}
        with mock.patch("apps.storefront.paystack.requests.get", return_value=ok):
            r = self.client.get(f"/api/public/invoices/{self.inv.public_token}/verify/?reference={ref}").json()
        self.assertEqual(r["status"], "paid")

    def test_export_is_tenant_scoped_and_formula_safe(self):
        Order.objects.create(client=self.a, total=Decimal("10"), notes="", external_order_id="=HYPERLINK(1)")
        Order.objects.create(client=self.b, total=Decimal("99"))
        self.client.force_authenticate(self.owner)
        body = b"".join(self.client.get("/api/exports/orders/").streaming_content).decode()
        self.assertIn("CL-A", body)
        self.assertNotIn("CL-B", body)
        self.assertIn("'=HYPERLINK", body)

    def test_charts(self):
        Order.objects.create(client=self.a, total=Decimal("50"), status=OrderStatus.PAID)
        self.client.force_authenticate(self.owner)
        d = self.client.get("/api/dashboard/charts/?days=7").json()
        self.assertEqual(len(d["series"]), 7)
        self.assertEqual(d["series"][-1]["revenue"], "50.00")

    def test_image_upload_validates_type(self):
        store = Client.objects.create(code="BZ-INTERNAL", business_name="Store", is_internal=True)
        p = Product.objects.create(client=store, sku="S1", name="Thing", status="active")
        self.client.force_authenticate(self.admin)
        buf = io.BytesIO()
        Image.new("RGB", (40, 40), "#2346D8").save(buf, "PNG")
        buf.name = "x.png"
        buf.seek(0)
        with self.settings(MEDIA_ROOT="/tmp/bz-test-media"):
            r = self.client.post("/api/product-images/", {"product": p.pk, "image": buf}, format="multipart")
            self.assertEqual(r.status_code, 201, r.content)
            self.assertTrue(p.all_image_urls[0].startswith("/media/products/"))
            bad = io.BytesIO(b"not an image")
            bad.name = "x.png"
            self.assertEqual(self.client.post("/api/product-images/", {"product": p.pk, "image": bad}, format="multipart").status_code, 400)

    def test_blog_cms(self):
        u = User.objects.create_user("mk", "mk@x.test", "pw-long-enough-1", role=Role.MARKETING)
        self.client.force_authenticate(u)
        self.client.post("/api/blog-posts/", {"title": "Hello world", "body": "Para one.\n\nPara two.", "status": "draft"}, format="json")
        self.client.force_authenticate(None)
        self.assertNotIn("hello-world", [p["slug"] for p in self.client.get("/api/public/blog/").json()])
        self.client.force_authenticate(u)
        pid = self.client.get("/api/blog-posts/?search=Hello").json()["results"][0]["id"]
        self.client.patch(f"/api/blog-posts/{pid}/", {"status": "published"}, format="json")
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/public/blog/hello-world/").json()["title"], "Hello world")
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get("/api/blog-posts/").status_code, 403)
