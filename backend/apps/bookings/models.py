import uuid

from django.conf import settings
from django.db import models
from django.db.models import Q

from apps.marketplace.models import Session


class BookingStatus(models.TextChoices):
    PENDING_PAYMENT = "PENDING_PAYMENT", "Pending Payment"
    CONFIRMED = "CONFIRMED", "Confirmed"
    CANCELLED = "CANCELLED", "Cancelled"
    EXPIRED = "EXPIRED", "Expired"
    FAILED = "FAILED", "Payment Failed"


class PaymentStatus(models.TextChoices):
    NOT_REQUIRED = "NOT_REQUIRED", "Free Session"
    PENDING = "PENDING", "Pending"
    PAID = "PAID", "Paid"
    FAILED = "FAILED", "Failed"
    REFUNDED = "REFUNDED", "Refunded"


class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    status = models.CharField(
        max_length=20,
        choices=BookingStatus.choices,
        default=BookingStatus.PENDING_PAYMENT,
        db_index=True,
    )
    payment_status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    amount_inr = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    expires_at = models.DateTimeField(null=True, blank=True, db_index=True)
    confirmation_email_sent = models.BooleanField(default=False)
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings_booking"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "status"], name="bkg_user_status_idx"),
            models.Index(fields=["session", "status"], name="bkg_session_status_idx"),
        ]
        constraints = [
            # Prevents duplicate active bookings for the same user & session even under concurrency
            models.UniqueConstraint(
                fields=["user", "session"],
                condition=Q(status__in=["PENDING_PAYMENT", "CONFIRMED"]),
                name="uniq_active_booking_per_user_session",
            ),
        ]

    def __str__(self):
        return f"Booking {self.id} — {self.user.email} -> {self.session.title} ({self.status})"


class Payment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    booking = models.OneToOneField(
        Booking,
        on_delete=models.CASCADE,
        related_name="payment",
    )
    provider = models.CharField(max_length=24, default="razorpay")  # razorpay | mock
    razorpay_order_id = models.CharField(max_length=120, unique=True, null=True, blank=True)
    razorpay_payment_id = models.CharField(max_length=120, unique=True, null=True, blank=True)
    razorpay_signature = models.CharField(max_length=256, blank=True)
    amount_paise = models.PositiveIntegerField(default=0)
    currency = models.CharField(max_length=8, default="INR")
    status = models.CharField(
        max_length=20,
        choices=PaymentStatus.choices,
        default=PaymentStatus.PENDING,
        db_index=True,
    )
    raw_metadata = models.JSONField(default=dict, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "bookings_payment"
        ordering = ["-created_at"]

    def __str__(self):
        return f"Payment {self.razorpay_order_id or self.id} ({self.status})"


class WebhookEvent(models.Model):
    """Idempotency ledger ensuring duplicate Razorpay webhook deliveries are safely ignored."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_id = models.CharField(max_length=180, unique=True, db_index=True)
    event_type = models.CharField(max_length=100)
    payload = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bookings_webhook_event"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.event_type} ({self.event_id})"
