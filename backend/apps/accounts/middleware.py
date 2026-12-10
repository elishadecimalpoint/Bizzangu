"""Users with two-factor enabled must have completed it in this session.

Closes the gap where someone could sign in through the Django admin login
(password only) and then use the admin or the API."""
from django.conf import settings
from django.contrib.auth import logout
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse

from . import security

EXEMPT_PREFIXES = ("/api/auth/", "/api/health/", "/static/", "/api/store/", "/api/public/")


class TwoFactorEnforcementMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        if (user is not None and user.is_authenticated and getattr(user, "totp_enabled", False)
                and not request.session.get("2fa_ok") and not request.path.startswith(EXEMPT_PREFIXES)):
            logout(request)
            if request.path.startswith("/api/"):
                return JsonResponse({"detail": "Two-factor verification required. Please sign in again."}, status=401)
            return HttpResponseRedirect(f"{settings.APP_URL.rstrip('/')}/login")
        return self.get_response(request)


class AdminAccessMiddleware:
    """Locks down the Django admin.

    - ADMIN_ALLOWED_IPS set: /admin answers 404 to every other address.
    - Password-only admin sign-in is off by default: /admin/login/ sends people to the app's
      sign-in, which enforces rate limits, account lockout and two-factor.
    - If password admin sign-in is switched on, it is rate limited and uses the same lockout."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path
        if not path.startswith("/admin"):
            return self.get_response(request)
        ip = security.client_ip(request)
        if settings.ADMIN_ALLOWED_IPS and not security.ip_allowed(ip, settings.ADMIN_ALLOWED_IPS):
            raise Http404
        if path.startswith("/admin/login"):
            user = getattr(request, "user", None)
            if not settings.ADMIN_PASSWORD_LOGIN:
                if user is not None and user.is_authenticated and user.is_staff:
                    return HttpResponseRedirect("/admin/")
                return HttpResponseRedirect(f"{settings.APP_URL.rstrip('/')}/login")
            if request.method == "POST":
                username = request.POST.get("username", "")
                if security.account_locked(username) or security.rate_limited(f"admin-login:{ip}", 10, 60):
                    return HttpResponse("Too many sign-in attempts. Please wait and try again.", status=429)
                response = self.get_response(request)
                # A failed admin sign-in re-renders the form (200); a success redirects.
                if response.status_code == 200:
                    security.record_failure(username)
                else:
                    security.clear_failures(username)
                return response
        return self.get_response(request)
