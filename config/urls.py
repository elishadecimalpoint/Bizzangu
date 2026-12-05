from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Bizzangu Operations"
admin.site.site_title = "Bizzangu"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/", include("config.api_urls")),
    path("api/connect/", include("apps.connect.urls")),
]
