import logging
from urllib.parse import urlencode

from django.conf import settings
from django.http import HttpResponseRedirect
from rest_framework import parsers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User, UserRole
from .serializers import (
    AvatarUploadSerializer,
    RoleOnboardingSerializer,
    UserProfileSerializer,
)
from .services import (
    OAUTH_STATE_COOKIE,
    OAuthError,
    build_google_authorization_url,
    clear_refresh_cookie,
    exchange_google_code_for_profile,
    get_or_create_google_user,
    issue_jwt_tokens,
    set_refresh_cookie,
    verify_state_cookie,
)
from .throttles import AuthRateThrottle, UploadRateThrottle

logger = logging.getLogger(__name__)


def _verify_csrf_for_cookie_auth(request):
    """Protect cookie-based refresh/logout endpoints against CSRF."""
    origin = request.headers.get("Origin")
    if origin and origin.rstrip("/") not in {o.rstrip("/") for o in settings.CORS_ALLOWED_ORIGINS}:
        return False
    # Custom header forces CORS preflight on cross-site XHR/fetch requests
    if request.headers.get("X-Requested-With") != "XMLHttpRequest":
        return False
    return True


class GoogleLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    def get(self, request):
        try:
            auth_url, signed_state_cookie = build_google_authorization_url()
        except OAuthError as exc:
            query = urlencode({"error": str(exc)})
            return HttpResponseRedirect(f"{settings.FRONTEND_URL}/auth/?{query}")

        response = HttpResponseRedirect(auth_url)
        response.set_cookie(
            key=OAUTH_STATE_COOKIE,
            value=signed_state_cookie,
            max_age=300,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite="Lax",
            path="/api/auth/google/",
        )
        return response


class GoogleCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    def get(self, request):
        if request.query_params.get("error"):
            query = urlencode({"error": "google_access_denied"})
            resp = HttpResponseRedirect(f"{settings.FRONTEND_URL}/auth/?{query}")
            resp.delete_cookie(OAUTH_STATE_COOKIE, path="/api/auth/google/")
            return resp

        code = request.query_params.get("code", "")
        state = request.query_params.get("state", "")
        state_cookie = request.COOKIES.get(OAUTH_STATE_COOKIE, "")

        try:
            code_verifier = verify_state_cookie(state_cookie, state)
            profile = exchange_google_code_for_profile(code, code_verifier)
            user, _ = get_or_create_google_user(profile)
            tokens = issue_jwt_tokens(user)
        except OAuthError as exc:
            logger.warning("Google OAuth callback error: %s", exc)
            query = urlencode({"error": str(exc)})
            resp = HttpResponseRedirect(f"{settings.FRONTEND_URL}/auth/?{query}")
            resp.delete_cookie(OAUTH_STATE_COOKIE, path="/api/auth/google/")
            return resp

        resp = HttpResponseRedirect(f"{settings.FRONTEND_URL}/auth/callback/")
        resp.delete_cookie(OAUTH_STATE_COOKIE, path="/api/auth/google/")
        set_refresh_cookie(resp, tokens["refresh"])
        return resp


class AuthConfigView(APIView):
    """Public capability flags so the frontend knows what providers/modes are active."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        google_configured = bool(
            settings.GOOGLE_OAUTH_CLIENT_ID and settings.GOOGLE_OAUTH_CLIENT_SECRET
        )
        razorpay_configured = bool(
            settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET
        )
        mock_allowed = (
            settings.PAYMENT_MODE == "mock"
            and settings.ALLOW_MOCK_PAYMENTS
            and settings.DEBUG
        )
        return Response(
            {
                "google_oauth_enabled": google_configured,
                "razorpay_enabled": razorpay_configured,
                "razorpay_key_id": settings.RAZORPAY_KEY_ID if razorpay_configured else "",
                "payment_mode": "mock" if mock_allowed else "razorpay",
                "mock_payments_enabled": mock_allowed,
            }
        )


class TokenRefreshCookieView(APIView):
    """Rotate HttpOnly refresh cookie and return a fresh short-lived access token."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        if not _verify_csrf_for_cookie_auth(request):
            return Response(
                {"detail": "CSRF validation failed."},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if not raw_refresh:
            return Response(
                {"detail": "Authentication session not found."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        try:
            old_refresh = RefreshToken(raw_refresh)
            user_id = old_refresh.get("user_id")
            user = User.objects.get(id=user_id, is_active=True)

            # Rotate and blacklist previous refresh token
            if settings.SIMPLE_JWT.get("BLACKLIST_AFTER_ROTATION"):
                old_refresh.blacklist()

            tokens = issue_jwt_tokens(user)
        except (TokenError, User.DoesNotExist):
            resp = Response(
                {"detail": "Session expired. Please sign in again."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            clear_refresh_cookie(resp)
            return resp

        resp = Response(
            {
                "access": tokens["access"],
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
        set_refresh_cookie(resp, tokens["refresh"])
        return resp


class LogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        if not _verify_csrf_for_cookie_auth(request):
            return Response(
                {"detail": "CSRF validation failed."},
                status=status.HTTP_403_FORBIDDEN,
            )

        raw_refresh = request.COOKIES.get(settings.REFRESH_COOKIE_NAME)
        if raw_refresh:
            try:
                RefreshToken(raw_refresh).blacklist()
            except TokenError:
                pass

        resp = Response({"detail": "Signed out successfully."}, status=status.HTTP_200_OK)
        clear_refresh_cookie(resp)
        return resp


class RoleOnboardingView(APIView):
    """Allow a newly signed-up user to choose USER or CREATOR once during onboarding."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        user = request.user
        if user.role_selected:
            return Response(
                {"detail": "Role has already been selected."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = RoleOnboardingSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user.role = serializer.validated_data["role"]
        user.role_selected = True
        user.save(update_fields=["role", "role_selected", "updated_at"])

        tokens = issue_jwt_tokens(user)
        resp = Response(
            {
                "access": tokens["access"],
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
        set_refresh_cookie(resp, tokens["refresh"])
        return resp


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserProfileSerializer(request.user).data)

    def patch(self, request):
        serializer = UserProfileSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class UpgradeToCreatorView(APIView):
    """Dedicated explicit endpoint allowing an existing USER to upgrade to CREATOR."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [AuthRateThrottle]

    def post(self, request):
        user = request.user
        if user.role == UserRole.CREATOR:
            return Response(
                {"detail": "You are already a Creator."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.role = UserRole.CREATOR
        user.role_selected = True
        user.save(update_fields=["role", "role_selected", "updated_at"])

        tokens = issue_jwt_tokens(user)
        resp = Response(
            {
                "access": tokens["access"],
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
        set_refresh_cookie(resp, tokens["refresh"])
        return resp


class AvatarUploadView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    throttle_classes = [UploadRateThrottle]

    def post(self, request):
        serializer = AvatarUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = request.user
        if user.avatar:
            user.avatar.delete(save=False)

        user.avatar = serializer.validated_data["avatar"]
        user.save(update_fields=["avatar", "updated_at"])
        return Response(UserProfileSerializer(user).data, status=status.HTTP_200_OK)
