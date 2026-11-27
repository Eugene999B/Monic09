"""Regression tests for MO9's self-hosted homepage photo and Phase 3 surfaces."""
from pathlib import Path
from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings


class Monic09HeroAssetTests(SimpleTestCase):
    def test_first_slide_is_replaced_with_large_bundled_image(self):
        root = Path(settings.BASE_DIR)
        photo = root / "marketplace/static/marketplace/monic09-home-hero-sharp.webp"
        self.assertTrue(photo.is_file(), "Large replacement image must be committed to GitHub")
        self.assertGreater(photo.stat().st_size, 100_000, "Reject the old blurry tiny image")
        image = photo.read_bytes()
        self.assertEqual(image[:4], b"RIFF")
        self.assertEqual(image[8:12], b"WEBP")
        html = (root / "marketplace/templates/marketplace/home.html").read_text()
        js = (root / "marketplace/static/marketplace/home-refresh.js").read_text()
        self.assertIn("monic09-home-hero-sharp.webp", html)
        self.assertIn("monic09-home-hero-sharp.webp", js)
        self.assertNotIn("monic09-market-retail-hero.webp", html)
        self.assertNotIn("monic09-market-retail-hero.webp", js)
        self.assertEqual(js.count('"/static/marketplace/monic09-home-hero-sharp.webp'), 5)
        self.assertIn('data-hero-count', html)
        self.assertIn("01 / 06", html)
        self.assertIn('id="mo9-hero-title"', html)
        self.assertNotIn("data-slide-pause", html)
        self.assertNotIn("data-slide-pause", js)
        self.assertIn("setInterval", js)
        self.assertIn("8500", js)
        self.assertIn("prefers-reduced-motion", js)

    def test_phase_three_css_scoped_and_responsive(self):
        root = Path(settings.BASE_DIR)
        for shell in ("templates/base.html", "marketplace/templates/marketplace/base.html"):
            markup = (root / shell).read_text()
            self.assertIn("monic09-atelier-commerce.css", markup)
        css = (root / "static/monic09-atelier-commerce.css").read_text()
        for name in ("#pos", ".finance-workspace", ".online-order-hero",
                     ".commerce-checkout-form", ".order-history-card",
                     'html[data-theme="dark"]', "prefers-reduced-motion"):
            self.assertIn(name, css)
        self.assertEqual(css.count("{"), css.count("}"))


@override_settings(ALLOWED_HOSTS=["monic09.invalid", "market.monic09.invalid",
                                  "staff.monic09.invalid"])
class Monic09HeroPublicTests(TestCase):
    def test_homepage_uses_large_bundled_first_photo(self):
        response = self.client.get("/", HTTP_HOST="monic09.invalid")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "monic09-home-hero-sharp")
        self.assertContains(response, "01 / 06")
        self.assertContains(response, "monic09-atelier-commerce")

    def test_market_still_shows_actual_catalogue(self):
        response = self.client.get("/market/", HTTP_HOST="market.monic09.invalid")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "monic09-atelier-commerce")
        self.assertContains(response, "All products")
