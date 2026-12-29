import hashlib
import hmac
import logging
import uuid
from datetime import timedelta
from decimal import Decimal

import razorpay
from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.marketplace.cache import bump_catalog_version
from apps.marketplace.models import Session, SessionStatus

from .models import Booking, BookingStatus, Payment, PaymentStatus, WebhookEvent

logger = logging.getLogger(__name__)


class BookingDomainError(Exception):
    def __init__(self, message, status_code=400, code="booking_error"):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code


def _razorpay_configured():
    return bool(settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET)


def _mock_payments_allowed():
    return settings.PAYMENT_MODE == "mock" and settings.ALLOW_MOCK_PAYMENTS and settings.DEBUG


def _get_razorpay_client():
    return razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


def compute_amount_paise(amount_inr):
    return int((Decimal(str(amount_inr)) * Decimal("100")).quantize(Decimal("1")))


def _schedule_confirmation_email(booking_id):
    """Queue Celery confirmation task after DB commit so workers always see committed rows."""
    from .tasks import send_booking_confirmation_email

    transaction.on_commit(lambda: send_booking_confirmation_email.delay(str(booking_id)))


def create_booking_with_seat_lock(user, session_id):
    """
    Create a booking using row-level locking (`select_for_update`) on the Session
    so two users racing for the last seat can NEVER both succeed.
    """
    now = timezone.now()

    with transaction.atomic():
        try:
            session = Session.objects.select_for_update().get(pk=session_id)
        except Session.DoesNotExist as exc:
            raise BookingDomainError("Session not found.", status_code=404, code="not_found") from exc

        if session.status != SessionStatus.PUBLISHED:
            raise BookingDomainError("This session is not open for booking.", status_code=400, code="not_published")

        if session.end_time <= now:
            raise BookingDomainError("This session has already ended.", status_code=400, code="session_ended")

        if session.creator_id == user.id:
            raise BookingDomainError("Creators cannot book their own session.", status_code=400, code="self_booking")

        # Release any expired pending booking belonging to this user on this session first
        Booking.objects.filter(
            user=user,
            session=session,
            status=BookingStatus.PENDING_PAYMENT,
            expires_at__lte=now,
        ).update(status=BookingStatus.EXPIRED, updated_at=now)

        existing = Booking.objects.filter(
            user=user,
            session=session,
            status__in=[BookingStatus.CONFIRMED, BookingStatus.PENDING_PAYMENT],
        ).first()
        if existing:
            if existing.status == BookingStatus.CONFIRMED:
                raise BookingDomainError(
                    "You already have a confirmed booking for this session.",
                    status_code=409,
                    code="already_booked",
                )
            # Reuse existing active pending hold & payment order
            payment = getattr(existing, "payment", None)
            return existing, payment, False

        # Reclaim expired holds from other users before counting remaining seats
        Booking.objects.filter(
            session=session,
            status=BookingStatus.PENDING_PAYMENT,
            expires_at__lte=now,
        ).update(status=BookingStatus.EXPIRED, updated_at=now)

        active_seat_count = Booking.objects.filter(
            session=session,
            status__in=[BookingStatus.CONFIRMED, BookingStatus.PENDING_PAYMENT],
        ).count()

        if active_seat_count >= session.capacity:
            raise BookingDomainError(
                "Sorry, this session is fully booked.",
                status_code=409,
                code="sold_out",
            )

        is_free = Decimal(str(session.price_inr)) <= Decimal("0")

        try:
            if is_free:
                booking = Booking.objects.create(
                    user=user,
                    session=session,
                    status=BookingStatus.CONFIRMED,
                    payment_status=PaymentStatus.NOT_REQUIRED,
                    amount_inr=Decimal("0.00"),
                    expires_at=None,
                )
                bump_catalog_version()
                _schedule_confirmation_email(booking.id)
                return booking, None, True

            # Paid session: require Razorpay test config OR explicit local mock mode
            if not _razorpay_configured() and not _mock_payments_allowed():
                raise BookingDomainError(
                    "Payment gateway is not configured. Add Razorpay Test Mode keys (rzp_test_...) in .env "
                    "or set PAYMENT_MODE=mock and ALLOW_MOCK_PAYMENTS=true for local simulation.",
                    status_code=503,
                    code="payment_not_configured",
                )

            amount_paise = compute_amount_paise(session.price_inr)
            expires_at = now + timedelta(minutes=settings.BOOKING_HOLD_MINUTES)

            booking = Booking.objects.create(
                user=user,
                session=session,
                status=BookingStatus.PENDING_PAYMENT,
                payment_status=PaymentStatus.PENDING,
                amount_inr=session.price_inr,
                expires_at=expires_at,
            )

            if _mock_payments_allowed():
                order_id = f"order_mock_{uuid.uuid4().hex[:14]}"
                payment = Payment.objects.create(
                    booking=booking,
                    provider="mock",
                    razorpay_order_id=order_id,
                    amount_paise=amount_paise,
                    currency="INR",
                    status=PaymentStatus.PENDING,
                    raw_metadata={"mode": "mock_simulation"},
                )
            else:
                client = _get_razorpay_client()
                try:
                    rzp_order = client.order.create(
                        {
                            "amount": amount_paise,
                            "currency": "INR",
                            "receipt": f"ahoum_{str(booking.id)[:12]}",
                            "notes": {
                                "booking_id": str(booking.id),
                                "session_id": str(session.id),
                                "user_email": user.email,
                            },
                        }
                    )
                except Exception as exc:
                    logger.exception("Razorpay order creation failed for booking %s", booking.id)
                    raise BookingDomainError(
                        "Unable to initialize Razorpay payment order. Verify your test keys and try again.",
                        status_code=502,
                        code="razorpay_order_failed",
                    ) from exc

                payment = Payment.objects.create(
                    booking=booking,
                    provider="razorpay",
                    razorpay_order_id=rzp_order["id"],
                    amount_paise=amount_paise,
                    currency="INR",
                    status=PaymentStatus.PENDING,
                    raw_metadata={"receipt": rzp_order.get("receipt", "")},
                )

            bump_catalog_version()
            return booking, payment, True
        except IntegrityError as exc:
            raise BookingDomainError(
                "A conflicting booking already exists. Please refresh and try again.",
                status_code=409,
                code="conflict",
            ) from exc


def verify_razorpay_signature(order_id, payment_id, signature, secret):
    if not order_id or not payment_id or not signature or not secret:
        return False
    message = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(raw_body, provided_signature, webhook_secret):
    if not raw_body or not provided_signature or not webhook_secret:
        return False
    expected = hmac.new(webhook_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided_signature)


def _confirm_booking_payment_locked(booking, payment, payment_id, signature="", metadata=None):
    """Idempotently transition a locked Booking + Payment pair to CONFIRMED / PAID."""
    if booking.status == BookingStatus.CONFIRMED and payment.status == PaymentStatus.PAID:
        return booking

    now = timezone.now()
    payment.razorpay_payment_id = payment_id
    if signature:
        payment.razorpay_signature = signature
    payment.status = PaymentStatus.PAID
    payment.verified_at = now
    if metadata:
        payment.raw_metadata = {**payment.raw_metadata, **metadata}
    payment.save()

    booking.status = BookingStatus.CONFIRMED
    booking.payment_status = PaymentStatus.PAID
    booking.expires_at = None
    booking.save(update_fields=["status", "payment_status", "expires_at", "updated_at"])

    bump_catalog_version()
    _schedule_confirmation_email(booking.id)
    return booking


def verify_checkout_payment(user, order_id, payment_id, signature):
    with transaction.atomic():
        try:
            payment = (
                Payment.objects.select_for_update()
                .select_related("booking", "booking__session")
                .get(razorpay_order_id=order_id, booking__user=user)
            )
        except Payment.DoesNotExist as exc:
            raise BookingDomainError("Payment order not found.", status_code=404, code="order_not_found") from exc

        booking = Booking.objects.select_for_update().get(pk=payment.booking_id)

        if booking.status == BookingStatus.CONFIRMED and payment.status == PaymentStatus.PAID:
            return booking

        if booking.status in (BookingStatus.CANCELLED, BookingStatus.EXPIRED):
            raise BookingDomainError(
                "This booking hold has expired or was cancelled.",
                status_code=400,
                code="booking_inactive",
            )

        if payment.provider == "mock":
            if not _mock_payments_allowed():
                raise BookingDomainError("Simulated payments are disabled.", status_code=403, code="mock_disabled")
            mock_pid = payment_id or f"pay_mock_{uuid.uuid4().hex[:14]}"
            return _confirm_booking_payment_locked(
                booking, payment, mock_pid, signature="mock_verified", metadata={"simulated": True}
            )

        if not verify_razorpay_signature(order_id, payment_id, signature, settings.RAZORPAY_KEY_SECRET):
            payment.status = PaymentStatus.FAILED
            payment.save(update_fields=["status", "updated_at"])
            raise BookingDomainError(
                "Payment signature verification failed.",
                status_code=400,
                code="invalid_signature",
            )

        return _confirm_booking_payment_locked(
            booking,
            payment,
            payment_id=payment_id,
            signature=signature,
            metadata={"verified_via": "checkout_callback"},
        )


def process_razorpay_webhook(raw_body, provided_signature, event_id_header, payload):
    if not verify_webhook_signature(raw_body, provided_signature, settings.RAZORPAY_WEBHOOK_SECRET):
        raise BookingDomainError("Invalid webhook signature.", status_code=400, code="invalid_webhook_signature")

    event_type = payload.get("event", "")
    # Deterministic fallback event ID if Razorpay header is absent
    event_id = event_id_header or hashlib.sha256(raw_body).hexdigest()

    with transaction.atomic():
        event_obj, created = WebhookEvent.objects.get_or_create(
            event_id=event_id,
            defaults={"event_type": event_type, "payload": payload},
        )
        if not created and event_obj.processed:
            return {"status": "duplicate_ignored", "event_id": event_id}

        entity = (
            payload.get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )
        order_id = entity.get("order_id") or (
            payload.get("payload", {}).get("order", {}).get("entity", {}).get("id")
        )
        payment_id = entity.get("id", "")

        if order_id:
            payment = Payment.objects.select_for_update().filter(razorpay_order_id=order_id).first()
            if payment:
                booking = Booking.objects.select_for_update().get(pk=payment.booking_id)
                if event_type in ("payment.captured", "order.paid") and payment_id:
                    _confirm_booking_payment_locked(
                        booking,
                        payment,
                        payment_id=payment_id,
                        metadata={"verified_via": "webhook", "webhook_event_id": event_id},
                    )
                elif event_type == "payment.failed" and booking.status == BookingStatus.PENDING_PAYMENT:
                    payment.status = PaymentStatus.FAILED
                    payment.save(update_fields=["status", "updated_at"])
                    booking.status = BookingStatus.FAILED
                    booking.payment_status = PaymentStatus.FAILED
                    booking.save(update_fields=["status", "payment_status", "updated_at"])
                    bump_catalog_version()

        event_obj.processed = True
        event_obj.processed_at = timezone.now()
        event_obj.save(update_fields=["processed", "processed_at"])
        return {"status": "processed", "event_id": event_id, "event_type": event_type}


def cancel_user_booking(user, booking_id):
    with transaction.atomic():
        try:
            booking = (
                Booking.objects.select_for_update()
                .select_related("session")
                .get(pk=booking_id, user=user)
            )
        except Booking.DoesNotExist as exc:
            raise BookingDomainError("Booking not found.", status_code=404, code="not_found") from exc

        if booking.status in (BookingStatus.CANCELLED, BookingStatus.EXPIRED):
            raise BookingDomainError("Booking is already cancelled or expired.", status_code=400)

        if booking.session.end_time <= timezone.now():
            raise BookingDomainError("Past sessions cannot be cancelled.", status_code=400)

        booking.status = BookingStatus.CANCELLED
        booking.expires_at = None
        if booking.payment_status == PaymentStatus.PAID:
            booking.payment_status = PaymentStatus.REFUNDED
            Payment.objects.filter(booking=booking).update(
                status=PaymentStatus.REFUNDED, updated_at=timezone.now()
            )
        booking.save(update_fields=["status", "payment_status", "expires_at", "updated_at"])
        bump_catalog_version()
        return booking
