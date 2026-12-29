from django.core.cache import cache
from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, parsers, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsCreator, IsSessionOwner
from apps.accounts.throttles import UploadRateThrottle
from apps.bookings.models import Booking, BookingStatus

from .cache import CATALOG_TTL_SECONDS, build_catalog_cache_key, bump_catalog_version
from .filters import SessionFilter
from .models import Session, SessionCategory, SessionStatus
from .serializers import (
    SessionCoverUploadSerializer,
    SessionDetailSerializer,
    SessionListSerializer,
    SessionWriteSerializer,
)


def annotate_seat_counts(queryset):
    now = timezone.now()
    active_filter = Q(bookings__status=BookingStatus.CONFIRMED) | (
        Q(bookings__status=BookingStatus.PENDING_PAYMENT) & Q(bookings__expires_at__gt=now)
    )
    return queryset.annotate(
        seats_taken_annotated=Count("bookings", filter=active_filter, distinct=True)
    )


class CategoryListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            [{"value": choice.value, "label": choice.label} for choice in SessionCategory]
        )


class PublicSessionListView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = SessionListSerializer
    filterset_class = SessionFilter
    search_fields = ["title", "subtitle", "description", "creator__name", "language"]
    ordering_fields = ["start_time", "price_inr", "created_at"]
    ordering = ["start_time"]

    def get_queryset(self):
        qs = Session.objects.select_related("creator").filter(
            status=SessionStatus.PUBLISHED,
            end_time__gte=timezone.now(),
        )
        return annotate_seat_counts(qs)

    def list(self, request, *args, **kwargs):
        cache_key = build_catalog_cache_key(dict(request.query_params.lists()))
        cached = cache.get(cache_key)
        if cached is not None:
            response = Response(cached)
            response["X-Cache"] = "HIT"
            return response

        response = super().list(request, *args, **kwargs)
        cache.set(cache_key, response.data, timeout=CATALOG_TTL_SECONDS)
        response["X-Cache"] = "MISS"
        return response


class PublicSessionDetailView(generics.RetrieveAPIView):
    permission_classes = [AllowAny]
    serializer_class = SessionDetailSerializer

    def get_queryset(self):
        qs = Session.objects.select_related("creator")
        if self.request.user.is_authenticated:
            qs = qs.filter(Q(status=SessionStatus.PUBLISHED) | Q(creator=self.request.user))
        else:
            qs = qs.filter(status=SessionStatus.PUBLISHED)
        return annotate_seat_counts(qs)

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        if self.request.user.is_authenticated:
            session_id = self.kwargs.get("pk")
            ctx["user_booking"] = (
                Booking.objects.filter(
                    user=self.request.user,
                    session_id=session_id,
                    status__in=[BookingStatus.CONFIRMED, BookingStatus.PENDING_PAYMENT],
                )
                .order_by("-created_at")
                .first()
            )
        return ctx


class CreatorSessionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsCreator]
    pagination_class = None

    def get_queryset(self):
        qs = Session.objects.select_related("creator").filter(creator=self.request.user)
        return annotate_seat_counts(qs).order_by("-created_at")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return SessionWriteSerializer
        return SessionDetailSerializer

    def create(self, request, *args, **kwargs):
        serializer = SessionWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save(creator=request.user)
        bump_catalog_version()
        session = annotate_seat_counts(Session.objects.select_related("creator")).get(pk=session.pk)
        return Response(
            SessionDetailSerializer(session, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


class CreatorSessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsCreator, IsSessionOwner]
    lookup_field = "pk"

    def get_queryset(self):
        return annotate_seat_counts(Session.objects.select_related("creator"))

    def get_serializer_class(self):
        if self.request.method in ("PUT", "PATCH"):
            return SessionWriteSerializer
        return SessionDetailSerializer

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        serializer = SessionWriteSerializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()
        bump_catalog_version()
        session = annotate_seat_counts(Session.objects.select_related("creator")).get(pk=session.pk)
        return Response(SessionDetailSerializer(session, context={"request": request}).data)

    def perform_destroy(self, instance):
        # Soft-cancel if bookings exist so historical payment records stay intact
        if instance.bookings.exists():
            instance.status = SessionStatus.CANCELLED
            instance.save(update_fields=["status", "updated_at"])
        else:
            instance.delete()
        bump_catalog_version()


class CreatorSessionCoverUploadView(APIView):
    permission_classes = [IsCreator, IsSessionOwner]
    parser_classes = [parsers.MultiPartParser, parsers.FormParser]
    throttle_classes = [UploadRateThrottle]

    def post(self, request, pk):
        session = generics.get_object_or_404(Session, pk=pk)
        self.check_object_permissions(request, session)

        serializer = SessionCoverUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if session.cover_image:
            session.cover_image.delete(save=False)

        session.cover_image = serializer.validated_data["cover_image"]
        session.save(update_fields=["cover_image", "updated_at"])
        bump_catalog_version()

        session = annotate_seat_counts(Session.objects.select_related("creator")).get(pk=session.pk)
        return Response(
            SessionDetailSerializer(session, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )
