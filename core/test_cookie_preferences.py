from django.test import RequestFactory, SimpleTestCase, override_settings
from .cookie_preferences import context


@override_settings(MONIC09_GA4_MEASUREMENT_ID="G-ABC12345", ALLOWED_HOSTS=[".monic09.invalid"])
class CookieAnalyticsBoundaries(SimpleTestCase):
    def test_analytics_is_only_available_on_public_non_identifying_pages(self):
        factory = RequestFactory()
        for host, path, expected in [
            ("market.monic09.invalid", "/market/", "G-ABC12345"),
            ("monic09.invalid", "/about/", "G-ABC12345"),
            ("market.monic09.invalid", "/market/orders/private-reference/", ""),
            ("market.monic09.invalid", "/market/account/", ""),
            ("staff.monic09.invalid", "/", ""),
        ]:
            with self.subTest(host=host, path=path):
                request = factory.get(path, HTTP_HOST=host)
                self.assertEqual(context(request)["cookie_analytics_id"], expected)

    @override_settings(MONIC09_GA4_MEASUREMENT_ID='G-INVALID"><script>')
    def test_invalid_measurement_id_is_never_rendered(self):
        request = RequestFactory().get("/", HTTP_HOST="monic09.invalid")
        self.assertEqual(context(request)["cookie_analytics_id"], "")
