"""Brute-force protection shared by the API sign-in, two-factor step and Django admin.

Counters live in the shared database cache, so they hold across all server workers."""
import ipaddress

from django.conf import settings
from django.core.cache import cache

LOCKOUT_ATTEMPTS = int(getattr(settings, "LOGIN_LOCKOUT_ATTEMPTS", 10))
LOCKOUT_SECONDS = int(getattr(settings, "LOGIN_LOCKOUT_MINUTES", 15)) * 60


def client_ip(request) -> str:
    """The visitor's address as seen by our own proxy (last trusted X-Forwarded-For hop)."""
    proxies = int(getattr(settings, "TRUSTED_PROXY_COUNT", 1))
    xff = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if proxies > 0 and xff:
        hops = [h.strip() for h in xff.split(",") if h.strip()]
        if hops:
            return hops[-min(proxies, len(hops))]
    return request.META.get("REMOTE_ADDR", "")


def ip_allowed(ip: str, allowed: list[str]) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    for entry in allowed:
        try:
            if addr in ipaddress.ip_network(entry, strict=False):
                return True
        except ValueError:
            continue
    return False


def _key(username: str) -> str:
    return f"login-fail:{(username or '').strip().lower()}"


def account_locked(username: str) -> bool:
    """True after too many failed sign-ins for this username, from any IP address."""
    return cache.get(_key(username), 0) >= LOCKOUT_ATTEMPTS


def record_failure(username: str) -> None:
    key = _key(username)
    if cache.add(key, 1, LOCKOUT_SECONDS):
        return
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, LOCKOUT_SECONDS)


def clear_failures(username: str) -> None:
    cache.delete(_key(username))


def rate_limited(bucket: str, limit: int, seconds: int) -> bool:
    """Simple fixed-window counter; returns True once the limit is exceeded."""
    key = f"rl:{bucket}"
    if cache.add(key, 1, seconds):
        return False
    try:
        return cache.incr(key) > limit
    except ValueError:
        cache.set(key, 1, seconds)
        return False
