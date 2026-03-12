from rest_framework import serializers
from news.models import Publisher


class PublisherSerializer(serializers.ModelSerializer):
    """
    Serializer for the Publisher model.

    editors and journalists are represented as lists of user
    IDs in write operations (PrimaryKeyRelatedField) but we
    expose them as read-only counts in the list view to keep
    responses lightweight.

    The logo field is an ImageField — DRF handles returning
    the full URL path automatically when MEDIA_URL is configured
    in settings.
    """

    editor_count = serializers.SerializerMethodField()
    journalist_count = serializers.SerializerMethodField()

    class Meta:
        model = Publisher
        fields = [
            "id",
            "name",
            "description",
            "logo",
            "website",
            "created_at",
            "editor_count",
            "journalist_count",
        ]
        read_only_fields = ["id", "created_at"]

    def get_editor_count(self, obj):
        """
        Returns the number of editors assigned to this publisher.

        SerializerMethodField lets us add any computed value to
        the serialized output that doesn't map directly to a model
        field.
        """
        return obj.editors.count()

    def get_journalist_count(self, obj):
        """
        Returns the number of journalists assigned to this publisher.
        """
        return obj.journalists.count()
