from django.core.management import call_command
from django.test import Client, TestCase
from django.template import Template, Context
from .language_catalog import CATALOG, lookup
from .language_loader import instrument

class LanguageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("bootstrap")
    def test_switch_persists_across_public_surfaces(self):
        for code, password, market in (("tw","Ahintasɛm","Nneɛma nyinaa"),("fr","Mot de passe","Tous les produits"),("en","Password","All products")):
            with self.subTest(code=code):
                self.assertRedirects(self.client.post("/language/",{"language":code,"next":"/login/"}),"/login/")
                page=self.client.get("/login/")
                self.assertEqual(page["Content-Language"],code)
                self.assertContains(page,password)
                self.assertContains(page,'name="password"')
                self.assertContains(self.client.get("/market/"),market)
                self.assertContains(self.client.get("/"),'lang="'+code+'"')
    def test_security_and_redirect(self):
        self.assertEqual(self.client.get("/language/").status_code,405)
        self.assertEqual(self.client.post("/language/",{"language":"invalid"}).status_code,400)
        self.assertEqual(self.client.post("/language/",{"language":"fr","next":"//evil.example/"})["Location"],"/")
        self.assertEqual(Client(enforce_csrf_checks=True).post("/language/",{"language":"tw"}).status_code,403)
    def test_static_labels_not_data_or_implicit_option_values(self):
        source='<p>Cash</p><p>{{ name }}</p><select><option>Cash</option><option value="cash">Cash</option></select><script>const a="<p>Cash</p>";</script>'
        result=Template(instrument(source)).render(Context({"mo9_language":"fr","name":"Cash"}))
        self.assertIn("<p>Espèces</p><p>Cash</p>",result)
        self.assertIn('<option>Cash</option><option value="cash">Espèces</option>',result)
        self.assertIn('const a="<p>Cash</p>"',result)
    def test_static_translation_preserves_html_escaping(self):
        result=Template(instrument("<h2>Staff &amp; Customer SMS Center</h2>")).render(Context({"mo9_language":"en"}))
        self.assertEqual(result,"<h2>Staff &amp; Customer SMS Center</h2>")
    def test_catalogue(self):
        self.assertGreater(len(CATALOG),500)
        self.assertEqual(lookup("Unknown product", "tw"),"Unknown product")
        self.assertTrue(all(x["tw"] and x["fr"] for x in CATALOG.values()))

    def test_dashboard_date_and_labels(self):
        from datetime import date
        from django.utils.translation import override
        from .language_tags import mo9_date
        with override("tw"):
            self.assertEqual(mo9_date(date(2026,11,30)), "Dwoada, 30 Obubuo 2026")
        self.assertEqual(lookup("Command centre","tw"),"Adwuma sohwɛ beae")

    def test_reported_screen_fragments_are_translated(self):
        phrases=("The people behind your supply.","No matching contacts.","Damage / quality reason","Submit for approval","Quarantine register","No damaged stock has been quarantined.","Count blind","Start an inventory verification","No matching products.","No matching transactions within your permissions.","Name or phone number")
        for source in phrases:
            for code in ("tw","fr"):
                with self.subTest(source=source,code=code):
                    self.assertNotEqual(lookup(source,code),source)
                    rendered=Template(instrument("<p>"+source+"</p>")).render(Context({"mo9_language":code}))
                    self.assertNotIn(source,rendered)
