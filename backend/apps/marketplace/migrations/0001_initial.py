import uuid
from decimal import Decimal

import django.core.validators
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

import apps.marketplace.models


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Session",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=180)),
                ("subtitle", models.CharField(blank=True, max_length=240)),
                ("description", models.TextField()),
                (
                    "category",
                    models.CharField(
                        choices=[
                            ("MEDITATION", "Meditation"),
                            ("BREATHWORK", "Breathwork"),
                            ("SOUND_HEALING", "Sound Healing"),
                            ("YOGA", "Yoga & Movement"),
                            ("ASTROLOGY", "Astrology & Guidance"),
                            ("ONE_ON_ONE", "1:1 Coaching"),
                            ("WORKSHOP", "Group Workshop"),
                        ],
                        db_index=True,
                        default="MEDITATION",
                        max_length=32,
                    ),
                ),
                (
                    "price_inr",
                    models.DecimalField(
                        db_index=True,
                        decimal_places=2,
                        default=0,
                        max_digits=10,
                        validators=[django.core.validators.MinValueValidator(Decimal("0.00"))],
                    ),
                ),
                (
                    "capacity",
                    models.PositiveIntegerField(
                        default=12,
                        validators=[django.core.validators.MinValueValidator(1)],
                    ),
                ),
                ("start_time", models.DateTimeField(db_index=True)),
                ("end_time", models.DateTimeField()),
                ("duration_minutes", models.PositiveIntegerField(default=60)),
                ("language", models.CharField(default="English", max_length=60)),
                ("format_type", models.CharField(default="Live Online", max_length=40)),
                ("meeting_link", models.URLField(blank=True, max_length=500)),
                ("highlights", models.JSONField(blank=True, default=list)),
                (
                    "cover_image",
                    models.ImageField(
                        blank=True,
                        null=True,
                        upload_to=apps.marketplace.models.cover_upload_path,
                    ),
                ),
                ("cover_image_url", models.URLField(blank=True, max_length=500)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("DRAFT", "Draft"),
                            ("PUBLISHED", "Published"),
                            ("CANCELLED", "Cancelled"),
                        ],
                        db_index=True,
                        default="PUBLISHED",
                        max_length=16,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "creator",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="created_sessions",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "db_table": "marketplace_session",
                "ordering": ["start_time"],
                "indexes": [
                    models.Index(fields=["status", "start_time"], name="mkt_sess_status_start_idx"),
                    models.Index(fields=["category", "status"], name="mkt_sess_cat_status_idx"),
                    models.Index(fields=["creator", "status"], name="mkt_sess_creator_status_idx"),
                ],
            },
        ),
    ]
