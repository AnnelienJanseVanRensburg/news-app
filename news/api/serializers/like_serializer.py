from rest_framework import serializers
from news.models import Like


class LikeSerializer(serializers.ModelSerializer):
    """
    Serializer for reading Like data.

    Exposes which user liked which article and when. The user
    is represented as a string (username) via StringRelatedField
    to keep the response lightweight.

    Like toggling is handled by the toggle_like view endpoint
    rather than a standard create/destroy API action, so no
    write serializer is needed. This serializer is used for
    reading likes on an article detail response.
    """

    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Like
        fields = ["id", "user", "article", "created_at"]
        read_only_fields = ["id", "user", "article", "created_at"]
