import uuid
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class SessionCategory(models.TextChoices):
    MEDITATION = "MEDITATION", "Meditation"
    BREATHWORK = "BREATHWORK", "Breathwork"
    SOUND_HEALING = "SOUND_HEALING", "Sound Healing"
    YOGA = "YOGA", "Yoga & Movement"
    ASTROLOGY = "ASTROLOGY", "Astrology & Guidance"
    ONE_ON_ONE = "ONE_ON_ONE", "1:1 Coaching"
    WORKSHOP = "WORKSHOP", "Group Workshop"


class SessionStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    PUBLISHED = "PUBLISHED", "Published"
    CANCELLED = "CANCELLED", "Cancelled"


def cover_upload_path(instance, filename):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "jpg"
    return f"covers/{instance.id}/{uuid.uuid4().hex}.{ext}"


class Session(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_sessions",
    )
    title = models.CharField(max_length=180)
    subtitle = models.CharField(max_length=240, blank=True)
    description = models.TextField()
    category = models.CharField(
        max_length=32,
        choices=SessionCategory.choices,
        default=SessionCategory.MEDITATION,
        db_index=True,
    )
    price_inr = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal("0.00"))],
        db_index=True,
    )
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)], default=12)
    start_time = models.DateTimeField(db_index=True)
    end_time = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(default=60)
    language = models.CharField(max_length=60, default="English")
    format_type = models.CharField(max_length=40, default="Live Online")
    meeting_link = models.URLField(max_length=500, blank=True)
    highlights = models.JSONField(default=list, blank=True)
    cover_image = models.ImageField(upload_to=cover_upload_path, null=True, blank=True)
    cover_image_url = models.URLField(max_length=500, blank=True)
    status = models.CharField(
        max_length=16,
        choices=SessionStatus.choices,
        default=SessionStatus.PUBLISHED,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "marketplace_session"
        ordering = ["start_time"]
        indexes = [
            models.Index(fields=["status", "start_time"], name="mkt_sess_status_start_idx"),
            models.Index(fields=["category", "status"], name="mkt_sess_cat_status_idx"),
            models.Index(fields=["creator", "status"], name="mkt_sess_creator_status_idx"),
        ]

    def __str__(self):
        return f"{self.title} ({self.category})"

    def save(self, *args, **kwargs):
        if self.start_time and self.end_time and self.end_time > self.start_time:
            self.duration_minutes = max(1, int((self.end_time - self.start_time).total_seconds() // 60))
        super().save(*args, **kwargs)

    @property
    def effective_cover_url(self):
        if self.cover_image:
            try:
                return self.cover_image.url
            except ValueError:
                return self.cover_image_url
        return self.cover_image_url

    @property
    def is_past(self):
        return self.end_time < timezone.now()
