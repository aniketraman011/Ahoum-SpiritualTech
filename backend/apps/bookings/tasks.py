import logging
from datetime import timedelta

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.marketplace.cache import bump_catalog_version

from .models import Booking, BookingStatus

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def send_booking_confirmation_email(self, booking_id):
    """Asynchronously send booking confirmation email via Mailpit/SMTP."""
    try:
        booking = (
            Booking.objects.select_related("user", "session", "session__creator")
            .get(pk=booking_id)
        )
    except Booking.DoesNotExist:
        logger.warning("Booking %s missing for confirmation email", booking_id)
        return "missing"

    if booking.confirmation_email_sent:
        return "already_sent"

    session = booking.session
    local_start = timezone.localtime(session.start_time).strftime("%a, %d %b %Y at %I:%M %p %Z")
    subject = f"Booking Confirmed: {session.title}"
    body = (
        f"Namaste {booking.user.name or 'Seeker'},\n\n"
        f"Your seat is confirmed for \"{session.title}\" with {session.creator.name}.\n\n"
        f"When: {local_start}\n"
        f"Duration: {session.duration_minutes} mins\n"
        f"Amount: {'Free' if booking.amount_inr == 0 else f'INR {booking.amount_inr}'}\n"
        f"Meeting Link: {session.meeting_link or 'Will be shared in your dashboard before the session.'}\n\n"
        f"View your bookings anytime at {settings.FRONTEND_URL}/dashboard/\n\n"
        f"Warmly,\nAhoum SpiritualTech Marketplace"
    )
    try:
        send_mail(
            subject=subject,
            message=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.user.email],
            fail_silently=False,
        )
        booking.confirmation_email_sent = True
        booking.save(update_fields=["confirmation_email_sent", "updated_at"])
        return "sent"
    except Exception as exc:
        logger.exception("Failed sending confirmation email for booking %s", booking_id)
        raise self.retry(exc=exc) from exc


@shared_task
def expire_stale_bookings():
    """Periodic Celery Beat task: release seats from expired unpaid bookings."""
    now = timezone.now()
    updated = Booking.objects.filter(
        status=BookingStatus.PENDING_PAYMENT,
        expires_at__lte=now,
    ).update(status=BookingStatus.EXPIRED, updated_at=now)

    if updated:
        bump_catalog_version()
        logger.info("Expired %s stale pending bookings.", updated)
    return updated


@shared_task
def send_upcoming_session_reminders():
    """Periodic Celery Beat task: remind confirmed attendees within the next 2 hours."""
    now = timezone.now()
    window_end = now + timedelta(hours=2)

    bookings = Booking.objects.select_related("user", "session").filter(
        status=BookingStatus.CONFIRMED,
        reminder_sent=False,
        session__start_time__gte=now,
        session__start_time__lte=window_end,
    )

    sent_count = 0
    for booking in bookings:
        session = booking.session
        local_start = timezone.localtime(session.start_time).strftime("%I:%M %p %Z")
        try:
            send_mail(
                subject=f"Reminder: {session.title} starts soon",
                message=(
                    f"Namaste {booking.user.name or 'Seeker'},\n\n"
                    f"Your session \"{session.title}\" begins at {local_start}.\n"
                    f"Join Link: {session.meeting_link or f'{settings.FRONTEND_URL}/dashboard/'}\n\n"
                    f"Take a slow breath and settle in early.\nAhoum"
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[booking.user.email],
                fail_silently=False,
            )
            booking.reminder_sent = True
            booking.save(update_fields=["reminder_sent", "updated_at"])
            sent_count += 1
        except Exception:
            logger.exception("Failed sending reminder email for booking %s", booking.id)

    return sent_count
