"""Explicit, device-local language preference. No external translation service."""
from django.conf import settings
from django.http import HttpResponseRedirect, HttpResponseBadRequest
from django.utils import translation
from django.utils.cache import patch_vary_headers
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_protect

CODES = {"en", "tw", "fr"}
COOKIE = "mo9_language"

class LanguageMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        code = request.COOKIES.get(COOKIE, "en")
        if code not in CODES:
            code = "en"
        request.mo9_language = code
        # Django's built-in validation translations are available in French.
        # The application catalogue supplies Asante Twi.
        with translation.override(code):
            response = self.get_response(request)
        if response.get("Content-Type", "").startswith("text/html"):
            response["Content-Language"] = code
            patch_vary_headers(response, ["Cookie"])
        return response

def context(request):
    return {"mo9_language": getattr(request, "mo9_language", "en")}

@require_POST
@csrf_protect
def set_language(request):
    code = request.POST.get("language")
    if code not in CODES:
        return HttpResponseBadRequest("Unsupported language.")
    target = request.POST.get("next", "/")
    if not target.startswith("/") or target.startswith("//") or not url_has_allowed_host_and_scheme(target, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        target = "/"
    response = HttpResponseRedirect(target)
    response["Cache-Control"] = "no-store"
    response.set_cookie(COOKIE, code, max_age=365*86400, secure=request.is_secure() or settings.SESSION_COOKIE_SECURE, httponly=True, samesite="Lax", path="/")
    return response
