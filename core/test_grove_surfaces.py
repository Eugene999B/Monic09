from django.core.management import call_command
from django.templatetags.static import static
from django.test import TestCase

class GrovePublicSurfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap")

    def test_simple_staff_and_public_pages_render(self):
        for path, title in (("/login/", "Staff sign in"), ("/", "Shop with us."), ("/market/", "All products"), ("/market/access/", "Sign in or create account")):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertContains(response, title)
                self.assertContains(response, static("mo9-simple.css"))
                self.assertContains(response, static("mo9-theme.css"))
                self.assertContains(response, "data-theme-toggle")
                self.assertContains(response, static("brand/favicon-32.png"))
                self.assertContains(response, static("brand/favicon-96.png"))
                self.assertNotContains(response, 'href="/apps/"')
                self.assertNotContains(response, 'href="/staff/app/"')
        self.assertContains(self.client.get("/"), "Staff login")
        login=self.client.get("/login/")
        self.assertContains(login,'name="username"')
        self.assertContains(login,'name="password"')
        self.assertContains(login,'csrfmiddlewaretoken')
        self.assertRedirects(self.client.get("/apps/"), "/market/")
