from decimal import Decimal
from unittest.mock import patch
from django.core.exceptions import ValidationError
from core.models import Company, Document, Payment, Stock
from .models import OnlineOrder, PaymentConfiguration, MarketPaymentAttempt, StockReservation
from .manual_orders import review_request
from . import services
from .tests import MarketFixtures


class ManualOrderModeTests(MarketFixtures):
    def setUp(self):
        super().setUp()
        Company.objects.update(online_payments_enabled=False)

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

    def test_checkout_and_staff_request_pages(self):
        session = self.client.session
        session["market_customer_id"] = self.customer.pk
        session["market_cart"] = {str(self.listing.pk): 2}
        session.save()
        page = self.client.get("/market/checkout/")
        self.assertContains(page, "Send order request")
        self.assertNotContains(page, "Make payment")
        response = self.client.post("/market/checkout/", {"fulfilment": "pickup", "recipient_name": self.customer.full_name, "phone": self.customer.phone, "email": self.customer.email, "customer_note": "Please call me"})
        self.assertEqual(response.status_code, 302)
        order = OnlineOrder.objects.get()
        self.assertEqual(order.status, "request_received")
        detail = self.client.get(response["Location"])
        self.assertContains(detail, "No online payment has been collected")
        self.client.logout()
        self.client.force_login(self.staff)
        self.staff.access.refresh_from_db()
        from django.utils import timezone
        session = self.client.session
        session["access_version"] = self.staff.access.session_version
        session["mfa_ok"] = True
        session["mfa_verified_at"] = timezone.now().timestamp()
        session["branch"] = self.branch.pk
        session.save()
        queue = self.client.get("/online-orders/")
        self.assertContains(queue, order.public_reference)
        detail = self.client.get("/online-orders/" + str(order.pk) + "/")
        self.assertContains(detail, "Please call me")
        self.assertNotContains(detail, "Verify with Paystack")
