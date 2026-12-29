import hashlib
import hmac
import json
from datetime import timedelta
from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.accounts.services import issue_jwt_tokens
from apps.bookings.models import Booking, BookingStatus, Payment, PaymentStatus
from apps.marketplace.models import Session, SessionCategory, SessionStatus


@override_settings(
    RAZORPAY_KEY_ID="rzp_test_unit_key",
    RAZORPAY_KEY_SECRET="unit_test_secret_abc",
    RAZORPAY_WEBHOOK_SECRET="unit_webhook_secret_xyz",
)
class BookingAndPaymentTests(TestCase):
    def setUp(self):
        cache.clear()
        self.creator = User.objects.create_user(
            email="guide@example.com",
            name="Guide",
            role=UserRole.CREATOR,
            role_selected=True,
        )
        self.user1 = User.objects.create_user(
            email="u1@example.com",
            name="User One",
            role=UserRole.USER,
            role_selected=True,
        )
        self.user2 = User.objects.create_user(
            email="u2@example.com",
            name="User Two",
            role=UserRole.USER,
            role_selected=True,
        )
        start = timezone.now() + timedelta(days=3)
        self.free_single_seat = Session.objects.create(
            creator=self.creator,
            title="Free Private Sit",
            description="Only one seat",
            category=SessionCategory.MEDITATION,
            price_inr=0,
            capacity=1,
            start_time=start,
            end_time=start + timedelta(hours=1),
            meeting_link="https://meet.google.com/confirmed-only",
            status=SessionStatus.PUBLISHED,
        )
        self.paid_session = Session.objects.create(
            creator=self.creator,
            title="Paid Sound Immersion",
            description="Resonant rest",
            category=SessionCategory.SOUND_HEALING,
            price_inr=799,
            capacity=5,
            start_time=start,
            end_time=start + timedelta(hours=1),
            meeting_link="https://meet.google.com/paid-link",
            status=SessionStatus.PUBLISHED,
        )

    def _auth_client(self, user):
        tokens = issue_jwt_tokens(user)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return c

    @patch("apps.bookings.tasks.send_booking_confirmation_email.delay")
    def test_single_seat_prevents_overbooking_and_reveals_link_after_booking(self, mock_delay):
        c1 = self._auth_client(self.user1)
        c2 = self._auth_client(self.user2)

        r1 = c1.post("/api/bookings/", {"session_id": str(self.free_single_seat.id)}, format="json")
        self.assertEqual(r1.status_code, 201)
        self.assertEqual(r1.data["booking"]["status"], BookingStatus.CONFIRMED)

        # Second user gets 409 sold_out
        r2 = c2.post("/api/bookings/", {"session_id": str(self.free_single_seat.id)}, format="json")
        self.assertEqual(r2.status_code, 409)
        self.assertEqual(r2.data["code"], "sold_out")

        # Confirmed user can now see meeting link on detail page
        detail = c1.get(f"/api/sessions/{self.free_single_seat.id}/")
        self.assertEqual(detail.data["meeting_link"], "https://meet.google.com/confirmed-only")

        # Unbooked user cannot see meeting link
        detail2 = c2.get(f"/api/sessions/{self.free_single_seat.id}/")
        self.assertEqual(detail2.data["meeting_link"], "")

    def test_creator_cannot_book_own_session(self):
        c = self._auth_client(self.creator)
        r = c.post("/api/bookings/", {"session_id": str(self.free_single_seat.id)}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data["code"], "self_booking")

    @patch("apps.bookings.tasks.send_booking_confirmation_email.delay")
    @patch("apps.bookings.services._get_razorpay_client")
    def test_razorpay_signature_verification_and_idempotent_webhook(self, mock_rzp, mock_delay):
        mock_rzp.return_value.order.create.return_value = {
            "id": "order_test_12345",
            "receipt": "ahoum_rcpt",
        }
        c1 = self._auth_client(self.user1)
        create_resp = c1.post("/api/bookings/", {"session_id": str(self.paid_session.id)}, format="json")
        self.assertEqual(create_resp.status_code, 201)
        self.assertEqual(create_resp.data["payment_order"]["order_id"], "order_test_12345")

        # Bad signature rejected
        bad = c1.post(
            "/api/payments/verify/",
            {
                "razorpay_order_id": "order_test_12345",
                "razorpay_payment_id": "pay_test_999",
                "razorpay_signature": "tampered_sig",
            },
            format="json",
        )
        self.assertEqual(bad.status_code, 400)

        # Valid HMAC signature confirms booking
        valid_sig = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode("utf-8"),
            b"order_test_12345|pay_test_999",
            hashlib.sha256,
        ).hexdigest()
        good = c1.post(
            "/api/payments/verify/",
            {
                "razorpay_order_id": "order_test_12345",
                "razorpay_payment_id": "pay_test_999",
                "razorpay_signature": valid_sig,
            },
            format="json",
        )
        self.assertEqual(good.status_code, 200)
        self.assertEqual(good.data["booking"]["status"], BookingStatus.CONFIRMED)

        # Webhook delivery & duplicate replay
        payload = {
            "event": "payment.captured",
            "payload": {"payment": {"entity": {"id": "pay_test_999", "order_id": "order_test_12345"}}},
        }
        raw = json.dumps(payload).encode("utf-8")
        wh_sig = hmac.new(
            settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
            raw,
            hashlib.sha256,
        ).hexdigest()
        client = APIClient()
        w1 = client.post(
            "/api/payments/webhook/razorpay/",
            data=raw,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=wh_sig,
            HTTP_X_RAZORPAY_EVENT_ID="evt_unique_1",
        )
        self.assertEqual(w1.status_code, 200)
        self.assertEqual(w1.data["status"], "processed")

        w2 = client.post(
            "/api/payments/webhook/razorpay/",
            data=raw,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=wh_sig,
            HTTP_X_RAZORPAY_EVENT_ID="evt_unique_1",
        )
        self.assertEqual(w2.status_code, 200)
        self.assertEqual(w2.data["status"], "duplicate_ignored")

        booking = Booking.objects.get(user=self.user1, session=self.paid_session)
        payment = Payment.objects.get(booking=booking)
        self.assertEqual(booking.status, BookingStatus.CONFIRMED)
        self.assertEqual(payment.status, PaymentStatus.PAID)
