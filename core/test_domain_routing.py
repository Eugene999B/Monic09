from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase, override_settings

from .domain_middleware import HOSTS, OfficialDomainMiddleware


@override_settings(ALLOWED_HOSTS=[*HOSTS, "testserver"])
class OfficialDomainTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = OfficialDomainMiddleware(lambda request: HttpResponse("served"))

    def test_canonical_hosts_keep_their_pages(self):
        for host, path in (("monic09.invalid", "/"), ("market.monic09.invalid", "/market/"),
                           ("staff.monic09.invalid", "/workspace/")):
            response = self.middleware(self.factory.get(path, HTTP_HOST=host))
            self.assertEqual(response.content, b"served")

    def test_shortcuts_and_old_links_choose_correct_origin(self):
        for host, path, target in (
            ("market.monic09.invalid", "/?q=rice", "market.monic09.invalid/market/?q=rice"),
            ("staff.monic09.invalid", "/", "staff.monic09.invalid/workspace/"),
            ("monic09.invalid", "/login/?next=/account/", "staff.monic09.invalid/login/?next=/account/"),
            ("www.monic09.invalid", "/", "monic09.invalid/"),
            ("staff.monic09.invalid", "/market/", "market.monic09.invalid/market/"),
            ("market.monic09.invalid", "/administration/", "staff.monic09.invalid/administration/"),
        ):
            response = self.middleware(self.factory.get(path, HTTP_HOST=host))
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response["Location"], "https://" + target)

    def test_wrong_host_writes_are_rejected_without_forwarding(self):
        for host, path in (("market.monic09.invalid", "/api/trades/"),
                           ("monic09.invalid", "/login/"), ("staff.monic09.invalid", "/market/cart/update/")):
            response = self.middleware(self.factory.post(path, HTTP_HOST=host))
            self.assertEqual(response.status_code, 409)
            self.assertNotIn("Location", response)

    def test_callbacks_assets_and_health_are_not_redirected(self):
        for host in HOSTS:
            for path in ("/health/", "/static/app.js", "/sms/delivery/",
                         "/market/payments/paystack/webhook/", "/whatsapp/webhook/"):
                response = self.middleware(self.factory.post(path, HTTP_HOST=host))
                self.assertEqual(response.content, b"served")

    def test_development_and_staff_map_requests_still_work(self):
        for host, path in (("testserver", "/login/"),
                           ("staff.monic09.invalid", "/market/location/search/?q=Accra")):
            self.assertEqual(self.middleware(self.factory.get(path, HTTP_HOST=host)).content, b"served")

    def test_staff_shared_tools_use_staff_authentication_on_staff_host(self):
        for path in ("/market/products/1/image/thumb/", "/market/gallery/1/image/full/",
                     "/market/support/conversations/1/typing/", "/market/returns/attachments/1/"):
            method = self.factory.post if path.endswith("/typing/") else self.factory.get
            response = self.middleware(method(path, HTTP_HOST="staff.monic09.invalid"))
            self.assertEqual(response.content, b"served")
