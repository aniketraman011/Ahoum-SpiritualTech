from django.utils import timezone
from rest_framework import serializers

from apps.accounts.serializers import UserPublicSerializer, validate_image_file

from .models import Session, SessionCategory, SessionStatus


class SessionListSerializer(serializers.ModelSerializer):
    creator = UserPublicSerializer(read_only=True)
    cover_image = serializers.SerializerMethodField()
    seats_taken = serializers.SerializerMethodField()
    seats_left = serializers.SerializerMethodField()
    category_label = serializers.CharField(source="get_category_display", read_only=True)
    is_past = serializers.BooleanField(read_only=True)

    class Meta:
        model = Session
        fields = (
            "id",
            "title",
            "subtitle",
            "category",
            "category_label",
            "price_inr",
            "capacity",
            "seats_taken",
            "seats_left",
            "start_time",
            "end_time",
            "duration_minutes",
            "language",
            "format_type",
            "cover_image",
            "status",
            "is_past",
            "creator",
        )

    def get_cover_image(self, obj):
        return obj.effective_cover_url

    def get_seats_taken(self, obj):
        return getattr(obj, "seats_taken_annotated", 0)

    def get_seats_left(self, obj):
        taken = getattr(obj, "seats_taken_annotated", 0)
        return max(0, obj.capacity - taken)


class SessionDetailSerializer(SessionListSerializer):
    meeting_link = serializers.SerializerMethodField()
    user_booking = serializers.SerializerMethodField()

    class Meta(SessionListSerializer.Meta):
        fields = SessionListSerializer.Meta.fields + (
            "description",
            "highlights",
            "meeting_link",
            "user_booking",
            "created_at",
            "updated_at",
        )

    def get_meeting_link(self, obj):
        """Expose meeting link only to the creator or a user with a CONFIRMED booking."""
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return ""
        if obj.creator_id == request.user.id:
            return obj.meeting_link
        user_booking = self.context.get("user_booking")
        if user_booking and user_booking.status == "CONFIRMED":
            return obj.meeting_link
        return ""

    def get_user_booking(self, obj):
        user_booking = self.context.get("user_booking")
        if not user_booking:
            return None
        return {
            "id": str(user_booking.id),
            "status": user_booking.status,
            "payment_status": user_booking.payment_status,
            "expires_at": user_booking.expires_at.isoformat() if user_booking.expires_at else None,
        }


class SessionWriteSerializer(serializers.ModelSerializer):
    category = serializers.ChoiceField(choices=SessionCategory.choices)
    status = serializers.ChoiceField(choices=SessionStatus.choices, required=False)

    class Meta:
        model = Session
        fields = (
            "id",
            "title",
            "subtitle",
            "description",
            "category",
            "price_inr",
            "capacity",
            "start_time",
            "end_time",
            "language",
            "format_type",
            "meeting_link",
            "highlights",
            "cover_image_url",
            "status",
        )
        read_only_fields = ("id",)

    def validate_highlights(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError("Highlights must be a list of strings.")
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        return cleaned[:8]

    def validate(self, attrs):
        start_time = attrs.get("start_time", getattr(self.instance, "start_time", None))
        end_time = attrs.get("end_time", getattr(self.instance, "end_time", None))
        if start_time and end_time and end_time <= start_time:
            raise serializers.ValidationError({"end_time": "End time must be after start time."})
        if self.instance is None and start_time and start_time <= timezone.now():
            raise serializers.ValidationError({"start_time": "Session start time must be in the future."})
        return attrs


class SessionCoverUploadSerializer(serializers.Serializer):
    cover_image = serializers.ImageField(validators=[validate_image_file])
