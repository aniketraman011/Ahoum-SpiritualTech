import base64
import hashlib
import secrets
from urllib.parse import urlencode

import requests
from django.conf import settings
from django.core import signing
from django.db import transaction
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, UserRole

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
OAUTH_STATE_COOKIE = "ahoum_oauth_state"
OAUTH_STATE_SALT = "ahoum.google.oauth.state"


class OAuthError(Exception):
    """Raised when Google OAuth configuration or verification fails."""


def generate_pkce_pair():
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def build_google_authorization_url():
    if not settings.GOOGLE_OAUTH_CLIENT_ID or not settings.GOOGLE_OAUTH_CLIENT_SECRET:
        raise OAuthError("oauth_not_configured")

    state = secrets.token_urlsafe(32)
    code_verifier, code_challenge = generate_pkce_pair()

    params = {
        "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
        "access_type": "online",
    }
    signed_cookie = signing.dumps(
        {"state": state, "code_verifier": code_verifier},
        salt=OAUTH_STATE_SALT,
    )
    return f"{GOOGLE_AUTH_URL}?{urlencode(params)}", signed_cookie


def verify_state_cookie(cookie_value, returned_state):
    if not cookie_value or not returned_state:
        raise OAuthError("invalid_state")
    try:
        payload = signing.loads(cookie_value, salt=OAUTH_STATE_SALT, max_age=300)
    except signing.BadSignature as exc:
        raise OAuthError("invalid_state") from exc

    expected_state = payload.get("state", "")
    if not secrets.compare_digest(expected_state, returned_state):
        raise OAuthError("invalid_state")

    return payload.get("code_verifier", "")


def exchange_google_code_for_profile(code, code_verifier):
    if not code:
        raise OAuthError("missing_code")

    try:
        token_resp = requests.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_OAUTH_CLIENT_ID,
                "client_secret": settings.GOOGLE_OAUTH_CLIENT_SECRET,
                "redirect_uri": settings.GOOGLE_OAUTH_REDIRECT_URI,
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            },
            timeout=10,
        )
    except requests.RequestException as exc:
        raise OAuthError("token_exchange_failed") from exc

    if token_resp.status_code != 200:
        raise OAuthError("token_exchange_failed")

    token_data = token_resp.json()
    raw_id_token = token_data.get("id_token")
    if not raw_id_token:
        raise OAuthError("missing_id_token")

    try:
        id_info = google_id_token.verify_oauth2_token(
            raw_id_token,
            google_requests.Request(),
            settings.GOOGLE_OAUTH_CLIENT_ID,
            clock_skew_in_seconds=10,
        )
    except Exception as exc:
        raise OAuthError("invalid_id_token") from exc

    if not id_info.get("email_verified"):
        raise OAuthError("email_not_verified")

    return {
        "sub": id_info.get("sub"),
        "email": id_info.get("email", "").lower().strip(),
        "name": (id_info.get("name") or "").strip(),
        "picture": (id_info.get("picture") or "").strip(),
    }


@transaction.atomic
def get_or_create_google_user(profile):
    sub = profile["sub"]
    email = profile["email"]

    user = User.objects.select_for_update().filter(google_sub=sub).first()
    if user:
        updated_fields = []
        if not user.avatar_url and profile["picture"]:
            user.avatar_url = profile["picture"]
            updated_fields.append("avatar_url")
        if updated_fields:
            user.save(update_fields=updated_fields)
        return user, False

    existing_by_email = User.objects.select_for_update().filter(email=email).first()
    if existing_by_email:
        # Safe linking by verified Google email without overwriting role/custom profile
        if not existing_by_email.google_sub:
            existing_by_email.google_sub = sub
            if not existing_by_email.avatar_url and profile["picture"]:
                existing_by_email.avatar_url = profile["picture"]
            existing_by_email.save(update_fields=["google_sub", "avatar_url"])
        return existing_by_email, False

    user = User.objects.create_user(
        email=email,
        name=profile["name"] or email.split("@")[0],
        google_sub=sub,
        avatar_url=profile["picture"],
        role=UserRole.USER,
        role_selected=False,
    )
    return user, True


def issue_jwt_tokens(user):
    """Issue SimpleJWT access & refresh tokens with custom role claim."""
    refresh = RefreshToken.for_user(user)
    refresh["role"] = user.role
    refresh["email"] = user.email
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def set_refresh_cookie(response, refresh_token):
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=settings.JWT_REFRESH_DAYS * 24 * 60 * 60,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        path=settings.REFRESH_COOKIE_PATH,
    )


def clear_refresh_cookie(response):
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=settings.REFRESH_COOKIE_PATH,
        samesite=settings.COOKIE_SAMESITE,
    )
