import json
import uuid
from decimal import Decimal
from unittest.mock import patch
from django.test import TestCase, override_settings
from .models import Company, Document, Payment, Stock
from .tests import Fixtures


@override_settings(SMS_ENABLED=False, PAYSTACK_SECRET_KEY="test-only", PAYSTACK_POS_MOMO_ENABLED=True)
class ManualMomoTests(Fixtures, TestCase):
    def setUp(self):
        self.setup_data()
        self.authenticate_client()
        self.payload = {"kind": "sale", "items": [{"product": self.product.pk, "mode": "retail_unit", "quantity": 1}], "party": self.customer.pk, "payments": [{"method": "cash", "amount": "20.00"}, {"method": "momo", "amount": "30.00", "reference": "MANUAL-123"}]}

    def submit(self, key=None):
        return self.client.post("/api/trades/", json.dumps(self.payload), content_type="application/json", HTTP_IDEMPOTENCY_KEY=str(key or uuid.uuid4()))

    @patch("core.pos_paystack.requests.post")
    def test_manual_mixed_payment_posts_once_and_reconciles(self, provider):
        self.assertFalse(Company.objects.first().online_payments_enabled)
        self.assertEqual(self.submit().status_code, 400)
        self.assertFalse(Document.objects.exists())
        self.payload["manual_momo_confirmed"] = True
        key = uuid.uuid4()
        response = self.submit(key)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(self.submit(key).status_code, 200)
        doc = Document.objects.get()
        self.assertEqual(doc.total, Decimal("50.00"))
        self.assertEqual(doc.paid, Decimal("50.00"))
        self.assertEqual(Payment.objects.get(document=doc, method="momo").reference, "MANUAL-123")
        self.assertEqual(Stock.objects.get(branch=self.branch, product=self.product).quantity, 239)
        provider.assert_not_called()

    @patch("core.pos_paystack.requests.post")
    def test_online_mode_rejects_manual_bypass(self, provider):
        Company.objects.update(online_payments_enabled=True)
        self.payload["manual_momo_confirmed"] = True
        self.assertEqual(self.submit().status_code, 400)
        self.assertFalse(Document.objects.exists())
        provider.assert_not_called()
