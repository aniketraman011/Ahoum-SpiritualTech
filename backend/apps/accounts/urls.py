from django.urls import path

from .views import (
    AuthConfigView,
    AvatarUploadView,
    GoogleCallbackView,
    GoogleLoginView,
    LogoutView,
    ProfileView,
    RoleOnboardingView,
    TokenRefreshCookieView,
    UpgradeToCreatorView,
)

urlpatterns = [
    path("auth/config/", AuthConfigView.as_view(), name="auth-config"),
    path("auth/google/login/", GoogleLoginView.as_view(), name="google-login"),
    path("auth/google/callback/", GoogleCallbackView.as_view(), name="google-callback"),
    path("auth/token/refresh/", TokenRefreshCookieView.as_view(), name="token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/onboarding/role/", RoleOnboardingView.as_view(), name="role-onboarding"),
    path("profile/", ProfileView.as_view(), name="profile"),
    path("profile/avatar/", AvatarUploadView.as_view(), name="profile-avatar"),
    path("profile/upgrade-role/", UpgradeToCreatorView.as_view(), name="upgrade-role"),
]
