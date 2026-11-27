"""Crawl safety regression: public sites indexed, private staff not exposed."""
from unittest.mock import patch

from django.test import RequestFactory, SimpleTestCase, override_settings
from django.http import HttpResponse

from core.domain_middleware import OfficialDomainMiddleware
from marketplace.seo import robots, sitemap


@override_settings(ALLOWED_HOSTS=[
    "monic09.invalid", "market.monic09.invalid", "staff.monic09.invalid",
])
class SearchCrawlTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def _request(self, path, domain):
        return self.factory.get(path, secure=True, HTTP_HOST=domain)

    def test_company_robots_and_sitemap_are_public(self):
        rules = robots(self._request("/robots.txt", "monic09.invalid")).content.decode()
        self.assertIn("Allow: /", rules)
        self.assertIn("https://monic09.invalid/sitemap.xml", rules)
        xml = sitemap(self._request("/sitemap.xml", "monic09.invalid")).content.decode()
        self.assertIn("<loc>https://monic09.invalid/about/</loc>", xml)
        self.assertIn("<loc>https://monic09.invalid/wholesale/</loc>", xml)
        self.assertNotIn("/login/", xml)

    @patch("marketplace.seo.Product.objects.filter")
    @patch("marketplace.seo.MarketListing.objects.filter")
    def test_market_sitemap_exposes_only_listed_product_ids(self, queryset, product_categories):
        product_categories.return_value.exclude.return_value.values_list.return_value.distinct.return_value.order_by.return_value = ["Home & Cleaning", "Food & Drinks"]
        queryset.return_value.order_by.return_value.values_list.return_value.iterator.return_value = iter([21, 45])
        xml = sitemap(self._request("/sitemap.xml", "market.monic09.invalid")).content.decode()
        self.assertIn("https://market.monic09.invalid/market/categories/home-cleaning/", xml)
        self.assertIn("https://market.monic09.invalid/market/categories/food-drinks/", xml)
        self.assertIn("https://market.monic09.invalid/market/products/21/", xml)
        self.assertIn("https://market.monic09.invalid/market/products/45/", xml)
        self.assertNotIn("/market/account/", xml)
        queryset.assert_called_once_with(enabled=True, product__active=True)

    def test_staff_crawl_is_disallowed_and_responds_noindex(self):
        request = self._request("/workspace/", "staff.monic09.invalid")
        self.assertIn("Disallow: /", robots(self._request("/robots.txt", "staff.monic09.invalid")).content.decode())
        response = sitemap(self._request("/sitemap.xml", "staff.monic09.invalid"))
        self.assertEqual(response.status_code, 404)
        response = OfficialDomainMiddleware(lambda _: HttpResponse("private"))(request)
        self.assertEqual(response["X-Robots-Tag"], "noindex, nofollow, noarchive")
