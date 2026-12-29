from decimal import Decimal

from django.conf import settings
from django.db.models import Count, Q, Sum
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsCreator
from apps.accounts.throttles import BookingRateThrottle, PaymentRateThrottle, WebhookRateThrottle
from apps.marketplace.models import Session, SessionStatus

from .models import Booking, BookingStatus
from .serializers import (
    BookingCreateSerializer,
    BookingSerializer,
    CreatorBookingSerializer,
    PaymentVerifySerializer,
)
from .services import (
    BookingDomainError,
    cancel_user_booking,
    create_booking_with_seat_lock,
    process_razorpay_webhook,
    verify_checkout_payment,
)


class BookingListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if self.request.method == "POST":
            return [BookingRateThrottle()]
        return super().get_throttles()

    def get(self, request):
        scope = request.query_params.get("scope", "all")
        now = timezone.now()
        qs = Booking.objects.select_related("session", "session__creator", "payment").filter(
            user=request.user
        )
        if scope == "active":
            qs = qs.filter(
                status__in=[BookingStatus.CONFIRMED, BookingStatus.PENDING_PAYMENT],
                session__end_time__gte=now,
            )
        elif scope == "past":
            qs = qs.filter(
                Q(session__end_time__lt=now)
                | Q(status__in=[BookingStatus.CANCELLED, BookingStatus.EXPIRED, BookingStatus.FAILED])
            )
        return Response(BookingSerializer(qs, many=True).data)

    def post(self, request):
        serializer = BookingCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            booking, payment, created = create_booking_with_seat_lock(
                request.user, serializer.validated_data["session_id"]
            )
        except BookingDomainError as exc:
            return Response(
                {"detail": exc.message, "code": exc.code},
                status=exc.status_code,
            )

        booking_data = BookingSerializer(booking).data
        payload = {"booking": booking_data, "created": created}
        if payment:
            payload["payment_order"] = {
                "provider": payment.provider,
                "key_id": settings.RAZORPAY_KEY_ID if payment.provider == "razorpay" else "",
                "order_id": payment.razorpay_order_id,
                "amount_paise": payment.amount_paise,
                "currency": payment.currency,
                "prefill": {
                    "name": request.user.name,
                    "email": request.user.email,
                },
            }

        return Response(payload, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class BookingCancelView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [BookingRateThrottle]

    def post(self, request, pk):
        try:
            booking = cancel_user_booking(request.user, pk)
        except BookingDomainError as exc:
            return Response(
                {"detail": exc.message, "code": exc.code},
                status=exc.status_code,
            )
        return Response(BookingSerializer(booking).data)


class PaymentVerifyView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [PaymentRateThrottle]

    def post(self, request):
        serializer = PaymentVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            booking = verify_checkout_payment(
                user=request.user,
                order_id=serializer.validated_data["razorpay_order_id"],
                payment_id=serializer.validated_data["razorpay_payment_id"],
                signature=serializer.validated_data["razorpay_signature"],
            )
        except BookingDomainError as exc:
            return Response(
                {"detail": exc.message, "code": exc.code},
                status=exc.status_code,
            )

        return Response(
            {"detail": "Payment verified and booking confirmed.", "booking": BookingSerializer(booking).data},
            status=status.HTTP_200_OK,
        )


class RazorpayWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [WebhookRateThrottle]

    def post(self, request):
        raw_body = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")
        event_id = request.headers.get("X-Razorpay-Event-Id", "")
        payload = request.data if isinstance(request.data, dict) else {}
        try:
            result = process_razorpay_webhook(
                raw_body=raw_body,
                provided_signature=signature,
                event_id_header=event_id,
                payload=payload,
            )
        except BookingDomainError as exc:
            return Response(
                {"detail": exc.message, "code": exc.code},
                status=exc.status_code,
            )
        return Response(result, status=status.HTTP_200_OK)


class CreatorBookingListView(APIView):
    permission_classes = [IsCreator]

    def get(self, request):
        qs = (
            Booking.objects.select_related("user", "session", "payment")
            .filter(session__creator=request.user)
            .order_by("-created_at")
        )
        session_id = request.query_params.get("session_id")
        if session_id:
            qs = qs.filter(session_id=session_id)
        booking_status = request.query_params.get("status")
        if booking_status:
            qs = qs.filter(status=booking_status)
        return Response(CreatorBookingSerializer(qs, many=True).data)


class CreatorAnalyticsView(APIView):
    permission_classes = [IsCreator]

    def get(self, request):
        now = timezone.now()
        sessions = (
            Session.objects.filter(creator=request.user)
            .annotate(
                confirmed_count=Count(
                    "bookings", filter=Q(bookings__status=BookingStatus.CONFIRMED)
                ),
                pending_count=Count(
                    "bookings",
                    filter=Q(bookings__status=BookingStatus.PENDING_PAYMENT, bookings__expires_at__gt=now),
                ),
                revenue_inr=Sum(
                    "bookings__amount_inr",
                    filter=Q(bookings__status=BookingStatus.CONFIRMED),
                ),
            )
            .order_by("-start_time")
        )

        total_revenue = Decimal("0.00")
        total_confirmed = 0
        total_capacity = 0
        active_sessions = 0
        session_breakdown = []

        for s in sessions:
            rev = s.revenue_inr or Decimal("0.00")
            total_revenue += rev
            total_confirmed += s.confirmed_count
            if s.status == SessionStatus.PUBLISHED and s.end_time >= now:
                active_sessions += 1
            if s.status != SessionStatus.CANCELLED:
                total_capacity += s.capacity

            occupancy = round((s.confirmed_count / s.capacity) * 100, 1) if s.capacity else 0.0
            session_breakdown.append(
                {
                    "id": str(s.id),
                    "title": s.title,
                    "category": s.category,
                    "status": s.status,
                    "capacity": s.capacity,
                    "confirmed_bookings": s.confirmed_count,
                    "pending_bookings": s.pending_count,
                    "occupancy_pct": occupancy,
                    "revenue_inr": float(rev),
                    "start_time": s.start_time.isoformat(),
                }
            )

        avg_occupancy = round((total_confirmed / total_capacity) * 100, 1) if total_capacity else 0.0

        return Response(
            {
                "total_revenue_inr": float(total_revenue),
                "total_confirmed_bookings": total_confirmed,
                "active_sessions": active_sessions,
                "total_sessions": len(session_breakdown),
                "average_occupancy_pct": avg_occupancy,
                "sessions": session_breakdown,
            }
        )
