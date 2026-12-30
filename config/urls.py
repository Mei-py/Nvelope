from django.contrib import admin
from django.urls import include, path

from .views import health

urlpatterns = [
    path("health/", health, name="health"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("envelopes/", include("envelopes.urls")),
    path("transactions/", include("transactions.urls")),
    path("settings/", include("categories.urls")),
    path("", include("access.urls")),
]
