from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer
from apps.marketplace.serializers import SessionListSerializer

from .models import Booking, Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = (
            "id",
            "provider",
            "razorpay_order_id",
            "razorpay_payment_id",
            "amount_paise",
            "currency",
            "status",
            "verified_at",
        )


class BookingSerializer(serializers.ModelSerializer):
    session = SessionListSerializer(read_only=True)
    payment = PaymentSerializer(read_only=True)
    meeting_link = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = (
            "id",
            "session",
            "status",
            "payment_status",
            "amount_inr",
            "expires_at",
            "payment",
            "meeting_link",
            "is_active",
            "created_at",
            "updated_at",
        )

    def get_meeting_link(self, obj):
        if obj.status == "CONFIRMED":
            return obj.session.meeting_link
        return ""

    def get_is_active(self, obj):
        from django.utils import timezone

        return (
            obj.status in ("CONFIRMED", "PENDING_PAYMENT")
            and obj.session.end_time >= timezone.now()
        )


class CreatorBookingSerializer(serializers.ModelSerializer):
    user = UserPublicSerializer(read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)
    session_id = serializers.UUIDField(source="session.id", read_only=True)
    session_title = serializers.CharField(source="session.title", read_only=True)
    session_start_time = serializers.DateTimeField(source="session.start_time", read_only=True)
    razorpay_payment_id = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = (
            "id",
            "user",
            "user_email",
            "session_id",
            "session_title",
            "session_start_time",
            "status",
            "payment_status",
            "amount_inr",
            "razorpay_payment_id",
            "created_at",
        )

    def get_razorpay_payment_id(self, obj):
        payment = getattr(obj, "payment", None)
        return payment.razorpay_payment_id if payment else ""


class BookingCreateSerializer(serializers.Serializer):
    session_id = serializers.UUIDField()


class PaymentVerifySerializer(serializers.Serializer):
    razorpay_order_id = serializers.CharField(max_length=120)
    razorpay_payment_id = serializers.CharField(max_length=120, allow_blank=True, required=False, default="")
    razorpay_signature = serializers.CharField(max_length=256, allow_blank=True, required=False, default="")
