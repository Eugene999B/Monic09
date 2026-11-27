from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase


class BrandingConsistencyTests(SimpleTestCase):
    def test_legacy_brand_names_are_absent_from_source(self):
        forbidden = (("KO" + "PEX").casefold(), ("KO" + "FEX").casefold(), ("KO" + "FAD").casefold())
        allowed_suffixes = {".py", ".html", ".js", ".css", ".md", ".txt", ".yml", ".yaml", ".json", ".svg"}
        skip_parts = {".git", "staticfiles", "node_modules", "__pycache__", ".venv", "browser-artifacts"}
        offenders = []
        root = Path(settings.BASE_DIR)
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in allowed_suffixes:
                continue
            if any(part in skip_parts for part in path.parts):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore").casefold()
            except OSError:
                continue
            if any(term in content for term in forbidden):
                offenders.append(str(path.relative_to(root)))
        self.assertEqual(
            offenders,
            [],
            "Legacy company branding remains in: " + ", ".join(offenders),
        )


    def test_only_official_logo_asset_is_referenced(self):
        root = Path(settings.BASE_DIR)
        official = root / "static" / "brand" / "monic09-official-logo.svg"
        legacy_name = "monic09-" + "emblem.png"
        duplicate_name = "monic09-official-logo." + "jpg"
        legacy = root / "static" / "brand" / legacy_name
        duplicate = root / "static" / "brand" / duplicate_name
        self.assertTrue(official.exists(), "Official MO9 logo asset is missing.")
        self.assertFalse(legacy.exists(), "Legacy MO9 emblem must be removed.")
        self.assertFalse(duplicate.exists(), "A second MO9 logo asset must not remain.")

        allowed_suffixes = {".py", ".html", ".js", ".css", ".md", ".txt", ".yml", ".yaml", ".json"}
        skip_parts = {".git", "staticfiles", "node_modules", "__pycache__", ".venv", "browser-artifacts"}
        offenders = []
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in allowed_suffixes:
                continue
            if any(part in skip_parts for part in path.parts):
                continue
            try:
                content = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if legacy_name in content or duplicate_name in content:
                offenders.append(str(path.relative_to(root)))
        self.assertEqual(
            offenders,
            [],
            "Legacy or duplicate MO9 logo references remain in: " + ", ".join(offenders),
        )

    def test_grove_brand_has_one_generated_source(self):
        from io import BytesIO
        from PIL import Image
        from core.brand_art import official_logo_bytes
        from scripts.prepare_logo import prepare_logo
        brand = Path(settings.BASE_DIR) / "static" / "brand"
        prepare_logo()
        generated = Image.open(BytesIO(official_logo_bytes())).convert("RGBA")
        self.assertEqual(generated.size, (1240, 352))
        self.assertEqual(generated.getpixel((0,0))[3], 0)
        self.assertIsNotNone(generated.getchannel("A").getbbox())
        self.assertIn("data:image/png;base64,", (brand / "monic09-official-logo.svg").read_text("utf-8"))
        for name in ("favicon-96.png","favicon-48.png","favicon.ico","apple-touch-icon.png"):
            self.assertTrue((brand / name).exists())

    def test_favicon_is_dedicated_readable_mark(self):
        from PIL import Image, ImageChops
        from scripts.prepare_logo import prepare_logo, mark
        brand = Path(settings.BASE_DIR) / "static" / "brand"
        prepare_logo()
        for size in (48,96,180):
            with self.subTest(size=size), Image.open(brand / f"favicon-{size}.png") as actual:
                expected = mark().resize((size,size),Image.Resampling.LANCZOS)
                self.assertEqual(actual.size,(size,size))
                self.assertEqual(actual.convert("RGBA").tobytes(),expected.tobytes())

    def test_signature_mark_has_transparent_background_and_two_brand_colours(self):
        from scripts.prepare_logo import mark
        image = mark()
        self.assertEqual(image.getpixel((190, 176))[3], 0)
        colours = set(image.getdata())
        self.assertIn((24, 35, 58, 255), colours)
        self.assertIn((52, 86, 201, 255), colours)

    def test_favicon_endpoint_delivers_correct_type(self):
        from django.test import Client
        from django.test import override_settings
        with override_settings(ALLOWED_HOSTS=["monic09.invalid", "testserver"]):
            response = Client().get("/favicon.ico", HTTP_HOST="monic09.invalid")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/x-icon")
        self.assertIn("public", response["Cache-Control"])
        self.assertNotIn("X-Robots-Tag", response)
        response.close()

    def test_customer_auth_templates_have_branded_google_action(self):
        from pathlib import Path
        root = Path(settings.BASE_DIR)
        for template in ("access.html", "login.html"):
            path = root / "marketplace" / "templates" / "marketplace" / template
            source = path.read_text("utf-8")
            self.assertIn("monic09-google-button", source)
            self.assertIn("google_customer_login", source)
            self.assertIn("google-colour-mark", source)
            self.assertIn("customer-auth-premium.css", source)
