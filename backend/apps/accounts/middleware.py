"""Users with two-factor enabled must have completed it in this session.

Closes the gap where someone could sign in through the Django admin login
(password only) and then use the admin or the API."""
from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpResponseRedirect, JsonResponse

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
