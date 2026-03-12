from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from news.models import CustomUser


class RegisterSerializer(serializers.ModelSerializer):
    """
    Serializer for user registration.

    We define password as a write-only field so it is never
    included in any response — once set, it should never be
    readable via the API. We also add a password2 confirmation
    field and validate that both passwords match before saving.

    validate_password() runs Django's built-in password strength
    validators defined in AUTH_PASSWORD_VALIDATORS in settings.py.
    """

    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        help_text="Password must meet the minimum strength requirements.",
    )
    password2 = serializers.CharField(
        write_only=True,
        required=True,
        help_text="Repeat the password for confirmation.",
    )

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "username",
            "email",
            "password",
            "password2",
            "role",
        ]
        read_only_fields = ["id"]

    def validate(self, attrs):
        """
        Object-level validation — runs after all individual field
        validators have passed. We check that both passwords match
        here because it requires comparing two fields at once.

        Raises a ValidationError if they don't match, which DRF
        returns as a 400 Bad Request with an error message.
        """
        if attrs["password"] != attrs["password2"]:
            raise serializers.ValidationError(
                {"password": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        """
        Creates and returns a new CustomUser.

        We remove password2 before creating the user since it
        is not a model field — it only exists for validation.
        We use create_user() instead of create() so Django
        hashes the password automatically before saving.
        """
        validated_data.pop("password2")
        user = CustomUser.objects.create_user(
            username=validated_data["username"],
            email=validated_data["email"],
            password=validated_data["password"],
            role=validated_data.get("role", CustomUser.Role.READER),
        )
        return user


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer for reading user data.

    Used in responses where we need to display user information
    such as article author details. Password is never included.
    """

    role_display = serializers.SerializerMethodField()

    class Meta:
        model = CustomUser
        fields = [
            "id",
            "username",
            "email",
            "role",
            "role_display",
        ]
        read_only_fields = ["id", "role_display"]

    def get_role_display(self, obj):
        """
        Returns the human-readable role label.
        e.g. "JOURNALIST" → "Journalist"
        """
        return obj.get_role_display()
