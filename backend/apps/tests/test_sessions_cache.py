from datetime import timedelta

from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.accounts.services import issue_jwt_tokens
from apps.marketplace.models import Session, SessionCategory, SessionStatus


class SessionCatalogAndCacheTests(TestCase):
    def setUp(self):
        cache.clear()
        self.creator = User.objects.create_user(
            email="creator1@example.com",
            name="Creator One",
            role=UserRole.CREATOR,
            role_selected=True,
        )
        self.other_creator = User.objects.create_user(
            email="creator2@example.com",
            name="Creator Two",
            role=UserRole.CREATOR,
            role_selected=True,
        )
        self.start = timezone.now() + timedelta(days=2)
        self.session = Session.objects.create(
            creator=self.creator,
            title="Morning Breathwork",
            subtitle="Calm your mind",
            description="Deep somatic breathwork.",
            category=SessionCategory.BREATHWORK,
            price_inr=500,
            capacity=10,
            start_time=self.start,
            end_time=self.start + timedelta(hours=1),
            meeting_link="https://meet.google.com/secret-link",
            status=SessionStatus.PUBLISHED,
        )

    def _auth_client(self, user):
        tokens = issue_jwt_tokens(user)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return c

    def test_public_catalog_caches_and_invalidates_on_create(self):
        client = APIClient()
        r1 = client.get("/api/sessions/")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r1["X-Cache"], "MISS")
        self.assertEqual(r1.data["count"], 1)

        r2 = client.get("/api/sessions/")
        self.assertEqual(r2["X-Cache"], "HIT")

        creator_client = self._auth_client(self.creator)
        new_start = timezone.now() + timedelta(days=5)
        create_resp = creator_client.post(
            "/api/creator/sessions/",
            {
                "title": "Evening Sound Bath",
                "subtitle": "Deep rest",
                "description": "Singing bowls immersion.",
                "category": SessionCategory.SOUND_HEALING,
                "price_inr": "899.00",
                "capacity": 8,
                "start_time": new_start.isoformat(),
                "end_time": (new_start + timedelta(hours=1)).isoformat(),
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, 201)

        r3 = client.get("/api/sessions/")
        self.assertEqual(r3["X-Cache"], "MISS")
        self.assertEqual(r3.data["count"], 2)

    def test_meeting_link_hidden_from_public(self):
        client = APIClient()
        r = client.get(f"/api/sessions/{self.session.id}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["meeting_link"], "")

    def test_creator_cannot_modify_another_creators_session(self):
        other = self._auth_client(self.other_creator)
        resp = other.patch(
            f"/api/creator/sessions/{self.session.id}/",
            {"title": "Hijacked"},
            format="json",
        )
        self.assertEqual(resp.status_code, 403)
