from pathlib import Path

from django.conf import settings
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers

from .models import User, UserRole


def validate_image_file(file_obj):
    if file_obj.size > settings.MAX_IMAGE_UPLOAD_BYTES:
        max_mb = settings.MAX_IMAGE_UPLOAD_BYTES // (1024 * 1024)
        raise serializers.ValidationError(f"Image size must not exceed {max_mb} MB.")

    ext = Path(file_obj.name).suffix.lower()
    if ext not in settings.ALLOWED_IMAGE_EXTENSIONS:
        allowed = ", ".join(sorted(settings.ALLOWED_IMAGE_EXTENSIONS))
        raise serializers.ValidationError(f"Unsupported image format. Allowed: {allowed}.")

    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img.verify()
        file_obj.seek(0)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise serializers.ValidationError("Uploaded file is not a valid image.") from exc

    return file_obj


class UserPublicSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "name", "bio", "role", "avatar")
        read_only_fields = fields

    def get_avatar(self, obj):
        return obj.effective_avatar_url


class UserProfileSerializer(serializers.ModelSerializer):
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (
            "id",
            "email",
            "name",
            "bio",
            "role",
            "role_selected",
            "avatar",
            "date_joined",
        )
        # Never allow privilege escalation through generic profile PATCH
        read_only_fields = ("id", "email", "role", "role_selected", "avatar", "date_joined")

    def get_avatar(self, obj):
        return obj.effective_avatar_url


class RoleOnboardingSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=UserRole.choices)


class AvatarUploadSerializer(serializers.Serializer):
    avatar = serializers.ImageField(validators=[validate_image_file])
