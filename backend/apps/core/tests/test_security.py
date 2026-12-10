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
