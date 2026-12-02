"""One-time, empty-business-only retail training dataset."""
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test.utils import override_settings
from core.models import Audit, Product, Party, Document, Stock, Movement, Closing, Worker, Company
from marketplace.models import MarketListing, OnlineOrder

class Command(BaseCommand):
    help = "Seed clearly marked Ghanaian retail trial records without external delivery."
    @transaction.atomic
    def handle(self, *args, **options):
        if Audit.objects.filter(action="showcase.seed.completed", reference="SHOWCASE-DATA-V1").exists():
            self.stdout.write("Retail trial already loaded; no duplicate records created.")
            return
        if any(model.objects.exists() for model in (Product, Party, Document, Stock, Movement, Closing, Worker, OnlineOrder)):
            self.stdout.write(self.style.WARNING("Retail trial skipped: existing business records detected; nothing changed."))
            return
        # The existing showcase fixture is synthetic, not a financial opening balance.
        # No provider calls, even if production integrations are configured.
        with override_settings(SMS_ENABLED=False, SMS_SANDBOX=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"):
            call_command("load_showcase_data", confirm_live_showcase=True)
            call_command("complete_showcase_data", confirm_live_showcase=True)
        # Keep listings private until the owner deliberately enables them.
        for i, product in enumerate(Product.objects.filter(sku__startswith="SHOW-").order_by("sku")):
            MarketListing.objects.create(product=product, enabled=False, featured=i<12,
                title=product.name, description="Trial listing only. Illustrative price and pack size; not verified for actual sale.",
                price_source="wholesale_pack" if i%3==0 and product.pack_size>1 else "retail_unit", sort_order=i)
        self.stdout.write(self.style.SUCCESS(f"RETAIL TRIAL READY: {Product.objects.filter(sku__startswith='SHOW-').count()} products; {Party.objects.filter(name__startswith='Showcase').count()} contacts; {Document.objects.count()} documents; {MarketListing.objects.count()} private trial listings."))
