from django.core.management import call_command
from django.test import TestCase

class GrovePublicSurfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap")

    def test_new_staff_login_and_public_home_render(self):
        for path, text in (("/login/", "Let's get to work."), ("/", "Everyday essentials."), ("/market/", "Find your everyday favourites."), ("/market/access/", "Good things")):
            with self.subTest(path=path):
                response=self.client.get(path)
                self.assertContains(response,text)
                self.assertContains(response,"mo9-grove.css")
        login=self.client.get("/login/")
        self.assertContains(login,'name="username"')
        self.assertContains(login,'name="password"')
        self.assertContains(login,'csrfmiddlewaretoken')
