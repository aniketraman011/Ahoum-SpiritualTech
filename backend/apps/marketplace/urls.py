from django.urls import path

from .views import (
    CategoryListView,
    CreatorSessionCoverUploadView,
    CreatorSessionDetailView,
    CreatorSessionListCreateView,
    PublicSessionDetailView,
    PublicSessionListView,
)

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category-list"),
    path("sessions/", PublicSessionListView.as_view(), name="session-list"),
    path("sessions/<uuid:pk>/", PublicSessionDetailView.as_view(), name="session-detail"),
    path("creator/sessions/", CreatorSessionListCreateView.as_view(), name="creator-session-list"),
    path("creator/sessions/<uuid:pk>/", CreatorSessionDetailView.as_view(), name="creator-session-detail"),
    path(
        "creator/sessions/<uuid:pk>/cover/",
        CreatorSessionCoverUploadView.as_view(),
        name="creator-session-cover",
    ),
]
