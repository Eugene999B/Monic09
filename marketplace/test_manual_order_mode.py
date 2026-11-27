from decimal import Decimal
from unittest.mock import patch
from django.core.exceptions import ValidationError
from core.models import Company, Document, Payment, Stock
from .models import OnlineOrder, PaymentConfiguration, MarketPaymentAttempt, StockReservation
from .manual_orders import review_request
from . import services
from .tests import MarketFixtures


class ManualOrderModeTests(MarketFixtures):
    @patch("marketplace.hubtel.requests.post")
    @patch("marketplace.services.requests.post")
    def test_order_requests_do_not_charge_reserve_or_post(self, paystack, hubtel):
        PaymentConfiguration.objects.create(online_price_markup_percent=Decimal("5"))
        order = self.order()
        self.assertTrue(order.is_order_request)
        self.assertEqual(order.status, "request_received")
        self.assertEqual(order.payment_status, "unpaid")
        self.assertEqual(order.total, Decimal("200.00"))
        self.assertTrue(order.customer_reference.startswith("MO9-"))
        self.assertFalse(StockReservation.objects.exists())
        self.assertFalse(MarketPaymentAttempt.objects.exists())
        self.assertFalse(Document.objects.exists())
        self.assertFalse(Payment.objects.exists())
        self.assertEqual(Stock.objects.get(branch=self.branch, product=self.product).quantity, 20)
        with self.assertRaises(ValidationError):
            services.initialize_paystack(order, "https://example.invalid")
        review_request(self.staff, order, "review", "Customer contacted")
        order.refresh_from_db()
        self.assertEqual(order.status, "request_reviewed")
        review_request(self.staff, order, "close", "Request handled")
        order.refresh_from_db()
        self.assertEqual(order.status, "request_closed")
        self.assertEqual(order.payment_status, "unpaid")
        self.assertFalse(Document.objects.exists())
        paystack.assert_not_called()
        hubtel.assert_not_called()

    def test_online_mode_creates_normal_reservation(self):
        Company.objects.update(online_payments_enabled=True)
        order = self.order()
        self.assertFalse(order.is_order_request)
        self.assertEqual(order.status, "awaiting_payment")
        self.assertTrue(order.reservations.exists())
        with self.assertRaises(ValidationError):
            review_request(self.staff, order, "review")

    def test_delivery_page_and_quote_are_disabled(self):
        self.assertEqual(self.client.get("/delivery/").status_code, 404)
        with self.assertRaises(ValidationError):
            services.delivery_quote("5.6", "-0.2")
