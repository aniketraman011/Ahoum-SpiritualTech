from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.marketplace.cache import bump_catalog_version
from apps.marketplace.models import Session, SessionCategory, SessionStatus


class Command(BaseCommand):
    help = "Seed curated spiritual wellness creators and sessions (idempotent)."

    def handle(self, *args, **options):
        if Session.objects.exists():
            self.stdout.write("Sessions already exist — skipping seed_demo.")
            return

        creators = [
            User.objects.get_or_create(
                email="ananya.mehta@ahoum.demo",
                defaults={
                    "name": "Ananya Mehta",
                    "bio": "Mindfulness facilitator & breathwork guide with 9 years blending somatic science and contemplative practice.",
                    "role": UserRole.CREATOR,
                    "role_selected": True,
                },
            )[0],
            User.objects.get_or_create(
                email="kabir.rao@ahoum.demo",
                defaults={
                    "name": "Kabir Rao",
                    "bio": "Sound therapist specializing in Tibetan singing bowls, nervous-system down-regulation, and deep rest immersions.",
                    "role": UserRole.CREATOR,
                    "role_selected": True,
                },
            )[0],
            User.objects.get_or_create(
                email="mira.nair@ahoum.demo",
                defaults={
                    "name": "Mira Nair",
                    "bio": "Vedic astrologer & reflective coach guiding seekers through life transitions with clarity and grounded perspective.",
                    "role": UserRole.CREATOR,
                    "role_selected": True,
                },
            )[0],
        ]

        local_now = timezone.localtime(timezone.now())
        base_day = local_now.replace(hour=0, minute=0, second=0, microsecond=0)
        # Next Saturday for the interactive weekend workshop
        days_until_sat = (5 - base_day.weekday()) % 7
        if days_until_sat == 0:
            days_until_sat = 7

        def at_local(days_ahead, hour, minute=0):
            return (base_day + timedelta(days=days_ahead, hours=hour, minutes=minute)).astimezone(
                timezone.get_current_timezone()
            )

        samples = [
            {
                "creator": creators[0],
                "title": "Dawn Prana: Nervous System Reset",
                "subtitle": "Guided coherent breathwork and stillness to begin your day anchored.",
                "description": "A deeply restorative morning circle combining gentle box breathing, alternate nostril balance, and 20 minutes of silent awareness. Designed for busy minds seeking steadiness without overwhelm.",
                "category": SessionCategory.BREATHWORK,
                "price_inr": 499,
                "capacity": 20,
                "start_time": at_local(1, 7, 0),
                "duration_hours": 1,
                "language": "English",
                "format_type": "Live Online",
                "meeting_link": "https://meet.google.com/ahoum-dawn-prana",
                "highlights": [
                    "Vagal-tone breathwork sequence",
                    "Guided body scan & stillness",
                    "Take-home 10-min audio practice note",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1506126613408-eca07ce68773?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[1],
                "title": "Evening Sound Bath & Deep Rest",
                "subtitle": "Harmonic singing bowls and yoga nidra for effortless sleep.",
                "description": "Drift out of chronic mental chatter through resonant bronze singing bowls, gentle humming breath, and structured yoga nidra. Ideal for unwinding mid-week stress.",
                "category": SessionCategory.SOUND_HEALING,
                "price_inr": 799,
                "capacity": 16,
                "start_time": at_local(2, 19, 0),
                "duration_hours": 1.25,
                "language": "English & Hindi",
                "format_type": "Live Online",
                "meeting_link": "https://meet.google.com/ahoum-sound-bath",
                "highlights": [
                    "Overtones recorded in studio clarity",
                    "25-minute guided yoga nidra",
                    "Best experienced with headphones",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1545389336-cf090694435e?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[0],
                "title": "Open Awareness Meditation Circle",
                "subtitle": "A welcoming free community sit for beginners and regular meditators.",
                "description": "Join fellow seekers for a gentle introduction to open-awareness meditation, followed by an optional reflective Q&A. No prior experience needed — just a quiet corner and curiosity.",
                "category": SessionCategory.MEDITATION,
                "price_inr": 0,
                "capacity": 30,
                "start_time": at_local(3, 18, 30),
                "duration_hours": 0.75,
                "language": "English",
                "format_type": "Live Community",
                "meeting_link": "https://meet.google.com/ahoum-open-circle",
                "highlights": [
                    "Beginner-friendly posture & breath cues",
                    "25-min guided practice",
                    "Optional journaling prompts",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1528715471579-d1bcf0ba5e83?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[2],
                "title": "1:1 Birth Chart Clarity Reading",
                "subtitle": "Personalised Vedic & psychological lens into your next 12 months.",
                "description": "A private 1-on-1 reflective conversation using your natal chart as a mirror for recurring patterns, strengths, career timing, and emotional seasons.",
                "category": SessionCategory.ASTROLOGY,
                "price_inr": 1999,
                "capacity": 3,
                "start_time": at_local(4, 17, 0),
                "duration_hours": 1,
                "language": "English",
                "format_type": "Private 1:1",
                "meeting_link": "https://meet.google.com/ahoum-chart-clarity",
                "highlights": [
                    "Dasha & transit overview",
                    "Grounded, non-fatalistic guidance",
                    "Written summary notes shared after",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1534447677768-be436bb09401?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[1],
                "title": "Somatic Slow Flow & Hip Release",
                "subtitle": "Unwind desk tension with unhurried, breath-led movement.",
                "description": "A slow-paced floor-focused movement class targeting fascia tension across hips, shoulders, and lower back. Emphasis is on sensation and ease rather than performance.",
                "category": SessionCategory.YOGA,
                "price_inr": 599,
                "capacity": 18,
                "start_time": at_local(5, 18, 0),
                "duration_hours": 1,
                "language": "English",
                "format_type": "Live Online",
                "meeting_link": "https://meet.google.com/ahoum-slow-flow",
                "highlights": [
                    "Gentle joint warm-up",
                    "Long-hold restorative stretches",
                    "Suitable for all body types",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1518611012118-696072aa579a?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[2],
                "title": "Mindful Boundaries & Emotional Mastery",
                "subtitle": "Interactive weekend workshop blending psychology and contemplative inquiry.",
                "description": "Learn practical frameworks for noticing emotional triggers, communicating clear boundaries kindly, and returning to calm presence in high-stakes relationships and work.",
                "category": SessionCategory.WORKSHOP,
                "price_inr": 1299,
                "capacity": 12,
                "start_time": at_local(days_until_sat, 11, 0),
                "duration_hours": 2,
                "language": "English",
                "format_type": "Interactive Workshop",
                "meeting_link": "https://meet.google.com/ahoum-boundaries",
                "highlights": [
                    "Live reflection exercises",
                    "Printable boundary workbook",
                    "Small-group facilitated sharing",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1499209974431-9dddcece7f88?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[0],
                "title": "1:1 Inner Dialogue Coaching",
                "subtitle": "Private inquiry session for stress, burnout, and personal transitions.",
                "description": "A compassionate one-on-one session designed to untangle rumination, clarify values, and co-create a sustainable daily grounding ritual.",
                "category": SessionCategory.ONE_ON_ONE,
                "price_inr": 2499,
                "capacity": 1,
                "start_time": at_local(6, 16, 0),
                "duration_hours": 1,
                "language": "English & Hindi",
                "format_type": "Private 1:1",
                "meeting_link": "https://meet.google.com/ahoum-inner-dialogue",
                "highlights": [
                    "Safe, confidential space",
                    "Custom 14-day reflection plan",
                    "Follow-up check-in prompt",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1508672019048-805c876b67e2?auto=format&fit=crop&w=1200&q=80",
            },
            {
                "creator": creators[1],
                "title": "New Moon Journaling & Stillness",
                "subtitle": "Set grounded intentions under the monthly lunar reset.",
                "description": "Combine candlelit guided meditation with structured reflective journaling prompts to close the past month cleanly and articulate focused intentions for the next cycle.",
                "category": SessionCategory.MEDITATION,
                "price_inr": 349,
                "capacity": 25,
                "start_time": at_local(8, 20, 0),
                "duration_hours": 1,
                "language": "English",
                "format_type": "Live Online",
                "meeting_link": "https://meet.google.com/ahoum-new-moon",
                "highlights": [
                    "Guided release meditation",
                    "5 deep reflection prompts",
                    "Quiet closing sound cue",
                ],
                "cover_image_url": "https://images.unsplash.com/photo-1470252649378-9c29740c9fa8?auto=format&fit=crop&w=1200&q=80",
            },
        ]

        for item in samples:
            start = item["start_time"]
            end = start + timedelta(hours=item["duration_hours"])
            Session.objects.create(
                creator=item["creator"],
                title=item["title"],
                subtitle=item["subtitle"],
                description=item["description"],
                category=item["category"],
                price_inr=item["price_inr"],
                capacity=item["capacity"],
                start_time=start,
                end_time=end,
                language=item["language"],
                format_type=item["format_type"],
                meeting_link=item["meeting_link"],
                highlights=item["highlights"],
                cover_image_url=item["cover_image_url"],
                status=SessionStatus.PUBLISHED,
            )

        bump_catalog_version()
        self.stdout.write(self.style.SUCCESS(f"Seeded {len(samples)} sessions across 3 creators."))
