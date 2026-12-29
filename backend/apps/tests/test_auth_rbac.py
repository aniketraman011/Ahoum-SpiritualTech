from django.conf import settings
from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User, UserRole
from apps.accounts.services import issue_jwt_tokens


class AuthAndRBACTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="seeker@example.com",
            name="Seeker One",
            role=UserRole.USER,
            role_selected=False,
        )
        self.creator = User.objects.create_user(
            email="guide@example.com",
            name="Guide One",
            role=UserRole.CREATOR,
            role_selected=True,
        )

    def _auth_client(self, user):
        tokens = issue_jwt_tokens(user)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        return c

    def test_unauthenticated_profile_rejected(self):
        resp = self.client.get("/api/profile/")
        self.assertEqual(resp.status_code, 401)

    def test_profile_patch_cannot_escalate_role(self):
        c = self._auth_client(self.user)
        resp = c.patch("/api/profile/", {"name": "Updated Name", "role": "CREATOR"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.name, "Updated Name")
        self.assertEqual(self.user.role, UserRole.USER)

    def test_onboarding_role_selection_once(self):
        c = self._auth_client(self.user)
        resp = c.post("/api/auth/onboarding/role/", {"role": "USER"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.data["user"]["role_selected"])

        # Second attempt rejected
        resp2 = c.post("/api/auth/onboarding/role/", {"role": "CREATOR"}, format="json")
        self.assertEqual(resp2.status_code, 400)

    def test_explicit_upgrade_to_creator(self):
        c = self._auth_client(self.user)
        resp = c.post("/api/profile/upgrade-role/")
        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.role, UserRole.CREATOR)

    def test_user_cannot_access_creator_endpoints(self):
        c = self._auth_client(self.user)
        self.assertEqual(c.get("/api/creator/sessions/").status_code, 403)
        self.assertEqual(c.get("/api/creator/analytics/").status_code, 403)
        self.assertEqual(c.get("/api/creator/bookings/").status_code, 403)

    def test_refresh_cookie_requires_csrf_header(self):
        tokens = issue_jwt_tokens(self.creator)
        self.client.cookies[settings.REFRESH_COOKIE_NAME] = tokens["refresh"]
        resp = self.client.post("/api/auth/token/refresh/")
        self.assertEqual(resp.status_code, 403)

        resp_ok = self.client.post(
            "/api/auth/token/refresh/",
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
            HTTP_ORIGIN="http://localhost",
        )
        self.assertEqual(resp_ok.status_code, 200)
        self.assertIn("access", resp_ok.data)
