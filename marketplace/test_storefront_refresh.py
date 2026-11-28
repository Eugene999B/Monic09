from django.templatetags.static import static
from .tests import MarketFixtures

class StorefrontRefreshTests(MarketFixtures):
    def test_catalogue_renders_real_prices_and_filters(self):
        page=self.client.get("/market/")
        self.assertContains(page, "Everyday shopping.")
        self.assertContains(page, static("marketplace/mo9-storefront.css"))
        self.assertContains(page, self.listing.display_name)
        self.assertContains(page, "GHS 100.00")
        self.assertContains(page, "Wholesale supply")
        self.assertContains(page, 'name="kind"')
        self.assertContains(self.client.get("/market/?kind=retail"), self.listing.display_name)
        self.assertNotContains(self.client.get("/market/?kind=wholesale"), self.listing.display_name)
        self.listing.price_source="wholesale_unit"
        self.listing.save(update_fields=["price_source"])
        self.assertContains(self.client.get("/market/?kind=wholesale"), "GHS 90.00")
        self.assertNotContains(self.client.get("/market/?kind=retail"), self.listing.display_name)

    def test_empty_catalogue_is_truthful(self):
        self.listing.enabled=False
        self.listing.save(update_fields=["enabled"])
        page=self.client.get("/market/")
        self.assertContains(page, "Our catalogue is being prepared.")
        self.assertContains(page, "Contact our team")
        self.assertNotContains(page, self.listing.display_name)
        self.assertNotContains(page, "Add to cart")
