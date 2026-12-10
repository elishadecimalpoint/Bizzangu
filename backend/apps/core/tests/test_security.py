from django.core.cache import cache
from rest_framework.test import APITestCase
from rest_framework.throttling import SimpleRateThrottle


class LoginRateLimitTests(APITestCase):
    """A fake X-Forwarded-For must not give an attacker a fresh rate-limit bucket."""

    def setUp(self):
        cache.clear()

    def tearDown(self):
        cache.clear()

    def _attempt(self, fake_ip):
        # Caddy appends the real client address as the last entry.
        return self.client.post("/api/auth/login/", {"username": "nobody", "password": "wrong-pass-123"},
                                HTTP_X_FORWARDED_FOR=f"{fake_ip}, 203.0.113.7")

    def test_spoofed_forwarded_for_is_still_limited(self):
        rates = dict(SimpleRateThrottle.THROTTLE_RATES, login="3/minute")
        original = SimpleRateThrottle.THROTTLE_RATES
        SimpleRateThrottle.THROTTLE_RATES = rates
        try:
            codes = [self._attempt(f"10.0.0.{i}").status_code for i in range(6)]
        finally:
            SimpleRateThrottle.THROTTLE_RATES = original
        self.assertEqual(codes[:3], [400, 400, 400])
        self.assertTrue(all(c == 429 for c in codes[3:]), codes)


import pyotp  # noqa: E402
from django.test import override_settings  # noqa: E402

from apps.accounts.models import Role, User  # noqa: E402


class AccountProtectionTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("staff", "staff@bz.test", "Strong-pass-123!", role=Role.ADMIN, is_staff=True)

    def tearDown(self):
        cache.clear()

    def _login(self, password, ip):
        return self.client.post("/api/auth/login/", {"username": "staff", "password": password}, format="json", REMOTE_ADDR=ip)

    @override_settings(LOGIN_LOCKOUT_ATTEMPTS=3)
    def test_account_locks_after_failures_from_many_addresses(self):
        from apps.accounts import security
        security.LOCKOUT_ATTEMPTS = 3
        try:
            for i in range(3):
                self.assertEqual(self._login("wrong-pass-123", f"198.51.100.{i}").status_code, 400)
            # even the right password is refused while locked, from a new address
            self.assertEqual(self._login("Strong-pass-123!", "198.51.100.99").status_code, 429)
        finally:
            security.LOCKOUT_ATTEMPTS = 10

    def test_successful_login_clears_failures_and_session_expires(self):
        self._login("wrong-pass-123", "198.51.100.1")
        r = self._login("Strong-pass-123!", "198.51.100.1")
        self.assertEqual(r.status_code, 200)
        self.assertLessEqual(self.client.session.get_expiry_age(), 12 * 3600)

    def _enable_2fa(self):
        self.client.force_login(self.user)
        secret = self.client.post("/api/auth/2fa/setup/").json()["secret"]
        self.client.post("/api/auth/2fa/enable/", {"code": pyotp.TOTP(secret).now()}, format="json")
        self.client.logout()
        return secret

    def test_totp_code_cannot_be_reused(self):
        secret = self._enable_2fa()
        code = pyotp.TOTP(secret).now()
        self._login("Strong-pass-123!", "198.51.100.1")
        self.assertEqual(self.client.post("/api/auth/login/verify/", {"code": code}, format="json").status_code, 200)
        self.client.logout()
        self._login("Strong-pass-123!", "198.51.100.1")
        self.assertEqual(self.client.post("/api/auth/login/verify/", {"code": code}, format="json").status_code, 400)

    def test_too_many_wrong_codes_restart_sign_in(self):
        self._enable_2fa()
        self._login("Strong-pass-123!", "198.51.100.1")
        for _ in range(5):
            r = self.client.post("/api/auth/login/verify/", {"code": "000000"}, format="json")
        self.assertIn("sign in again", r.json()["detail"])
        r = self.client.post("/api/auth/login/verify/", {"code": "000000"}, format="json")
        self.assertIn("expired", r.json()["detail"])


@override_settings(STORAGES={"default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
                            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}})
class AdminLockdownTests(APITestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user("boss", "b@bz.test", "Strong-pass-123!", role=Role.ADMIN, is_staff=True, is_superuser=True)

    def test_password_admin_login_redirects_to_app(self):
        r = self.client.get("/admin/login/")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].endswith("/login"))
        r = self.client.post("/admin/login/", {"username": "boss", "password": "Strong-pass-123!"})
        self.assertEqual(r.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_signed_in_staff_can_use_admin(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 200)

    @override_settings(ADMIN_ALLOWED_IPS=["203.0.113.0/24"])
    def test_admin_hidden_from_other_addresses(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/", REMOTE_ADDR="198.51.100.5").status_code, 404)
        self.assertEqual(self.client.get("/admin/", REMOTE_ADDR="203.0.113.9").status_code, 200)

    @override_settings(ADMIN_PASSWORD_LOGIN=True)
    def test_password_admin_login_is_rate_limited_when_enabled(self):
        codes = [self.client.post("/admin/login/", {"username": "boss", "password": "nope"}, REMOTE_ADDR="198.51.100.7").status_code
                 for _ in range(12)]
        self.assertEqual(codes[-1], 429)


class ShopperLockoutTests(APITestCase):
    def setUp(self):
        cache.clear()

    def test_shopper_account_locks(self):
        from apps.accounts import security
        security.LOCKOUT_ATTEMPTS = 2
        try:
            for _ in range(2):
                self.client.post("/api/store/account/login/", {"email": "a@x.test", "password": "nope-nope-1"}, format="json")
            r = self.client.post("/api/store/account/login/", {"email": "A@x.test", "password": "nope-nope-1"}, format="json")
            self.assertEqual(r.status_code, 429)
        finally:
            security.LOCKOUT_ATTEMPTS = 10


import base64  # noqa: E402
import json  # noqa: E402
from unittest import mock  # noqa: E402


class EbayDeletionWebhookTests(APITestCase):
    """A forged 'delete this buyer' notification must not erase anyone's data."""

    def setUp(self):
        from apps.clients.models import Client
        from apps.orders.models import Customer
        cache.clear()
        client = Client.objects.create(code="C-E", business_name="E")
        self.customer = Customer.objects.create(client=client, name="Real Buyer", email="buyer@x.test",
                                                channel="ebay", external_customer_id="buyer123")
        self.body = json.dumps({"metadata": {"topic": "MARKETPLACE_ACCOUNT_DELETION"},
                                "notification": {"notificationId": "n-1", "data": {"username": "buyer123", "userId": "u1"}}}).encode()

    def _post(self, signature=None):
        headers = {"HTTP_X_EBAY_SIGNATURE": signature} if signature else {}
        return self.client.post("/api/connect/webhooks/ebay/", self.body, content_type="application/json", **headers)

    def test_unsigned_deletion_is_not_processed(self):
        self.assertEqual(self._post().status_code, 200)  # eBay expects 200
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.name, "Real Buyer")

    def test_correctly_signed_deletion_is_processed(self):
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        from apps.connect.adapters.ebay import EbayAdapter
        private = ec.generate_private_key(ec.SECP256R1())
        pem = private.public_key().public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        sig = base64.b64encode(private.sign(self.body, ec.ECDSA(hashes.SHA1()))).decode()
        header = base64.b64encode(json.dumps({"alg": "ECDSA", "kid": "k1", "signature": sig, "digest": "SHA1"}).encode()).decode()
        with mock.patch.object(EbayAdapter, "is_configured", return_value=True), \
                mock.patch.object(EbayAdapter, "_public_key", return_value=pem):
            self.assertEqual(self._post(header).status_code, 200)
        self.customer.refresh_from_db()
        self.assertNotEqual(self.customer.name, "Real Buyer")

    def test_forged_signature_is_rejected(self):
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ec

        from apps.connect.adapters.ebay import EbayAdapter
        other = ec.generate_private_key(ec.SECP256R1()).public_key()
        pem = other.public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo).decode()
        header = base64.b64encode(json.dumps({"kid": "k1", "signature": base64.b64encode(b"junk").decode()}).encode()).decode()
        with mock.patch.object(EbayAdapter, "is_configured", return_value=True), \
                mock.patch.object(EbayAdapter, "_public_key", return_value=pem):
            self._post(header)
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.name, "Real Buyer")
