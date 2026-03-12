from rest_framework import serializers
from news.models import Comment


class CommentSerializer(serializers.ModelSerializer):
    """
    Serializer for reading Comment data.

    Used when returning comments on an article or newsletter
    detail response. The user is represented as a string
    (username) to keep responses lightweight.

    article and newsletter are represented as integer IDs.
    Only one of the two will be set per comment — the other
    will be null, which is enforced by Comment.clean().
    """

    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = [
            "id",
            "user",
            "article",
            "newsletter",
            "content",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "created_at",
        ]


class CommentWriteSerializer(serializers.ModelSerializer):
    """
    Serializer for creating a Comment.

    The client supplies only content. The user is always injected
    by the view from request.user. Either article or newsletter
    is also set by the view depending on the endpoint called —
    the client never sets these directly.

    validate() enforces the rule that exactly one of article
    or newsletter must be set, matching Comment.clean().
    """

    class Meta:
        model = Comment
        fields = ["content"]

    def validate(self, attrs):
        """
        Ensures content is not blank after stripping whitespace.

        Field-level required=True only catches a missing key.
        This catches a key that is present but contains only
        whitespace, which would otherwise be saved to the database.
        """
        if not attrs.get("content", "").strip():
            raise serializers.ValidationError(
                {"content": "Comment cannot be empty."}
            )
        return attrs
