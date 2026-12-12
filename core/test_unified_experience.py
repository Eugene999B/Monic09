from pathlib import Path
from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.templatetags.static import static


class UnifiedExperienceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap")

    def test_public_and_auth_shells_load_shared_design(self):
        for path in ("/", "/market/", "/market/access/", "/market/account/login/", "/login/", "/forgot-password/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, static("mo9-experience.css"))
        home = self.client.get("/")
        self.assertContains(home, 'id="home-product-search"')
        self.assertContains(home, 'action="/market/"')
        self.assertContains(home, "Staff login")
        market = self.client.get("/market/")
        self.assertContains(market, "data-mo9-filter")
        self.assertContains(market, 'name="min_price"')
        self.assertContains(market, 'name="stock"')
        login = self.client.get("/login/")
        self.assertContains(login, 'name="username"')
        self.assertContains(login, 'name="password"')
        self.assertContains(login, "csrfmiddlewaretoken")

    def test_staff_templates_and_css_keep_shared_theme(self):
        root = Path(settings.BASE_DIR)
        for name in ("base.html", "login.html", "auth_base.html", "staff_invitation_complete.html"):
            self.assertIn("mo9-experience.css", (root / "templates" / name).read_text())
        css = (root / "static" / "mo9-experience.css").read_text()
        self.assertEqual(css.count("{"), css.count("}"))
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("focus-visible", css)
