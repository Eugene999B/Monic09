from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from core.language import set_language

urlpatterns = [
    path("language/", set_language, name="mo9_language"),
    path(settings.STAFF_LOGIN_SLUG + "/technical-admin/", admin.site.urls),
    path("", include("marketplace.urls")),
    path("", include("core.urls")),
]
