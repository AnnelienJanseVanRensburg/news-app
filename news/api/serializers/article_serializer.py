from rest_framework import serializers
from news.models import Article
from .user_serializer import UserSerializer
from .category_serializer import CategorySerializer
from .tag_serializer import TagSerializer
from .publisher_serializer import PublisherSerializer


class ArticleSerializer(serializers.ModelSerializer):
    """
    Serializer for reading Article data (list and retrieve).

    For read operations we nest the full author, category and
    tag objects so the API response is self-contained and the
    client doesn't need to make extra requests to look them up.

    For write operations we use ArticleWriteSerializer below
    which accepts IDs instead of nested objects — it's much
    simpler to send {"category": 1, "tags": [2, 3]} than to
    send the full nested objects.

    author is set automatically from the authenticated user
    in the view, so it is always read-only here.
    """

    author = UserSerializer(read_only=True)
    category = CategorySerializer(read_only=True)
    publisher = PublisherSerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    status_display = serializers.SerializerMethodField()

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "excerpt",
            "content",
            "author",
            "category",
            "publisher",
            "tags",
            "status",
            "status_display",
            "featured_image",
            "created_at",
            "updated_at",
            "published_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "created_at",
            "updated_at",
            "published_at",
        ]

    def get_status_display(self, obj):
        """
        Returns the human-readable status label.
        e.g. "pending" → "Pending Review"
        """
        return obj.get_status_display()


class ArticleWriteSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating Article data.

    Accepts category and publisher as integer IDs and tags as
    a list of integer IDs. The author is not accepted in the
    request — it is always set to the authenticated user in
    the view's perform_create() method.

    We use PrimaryKeyRelatedField for tags so DRF handles
    the M2M assignment automatically after validation.
    """

    excerpt = serializers.CharField(required=False, allow_blank=True)
    tags = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Article.tags.field.related_model.objects.all(),
        required=False,
    )

    class Meta:
        model = Article
        fields = [
            "id",
            "title",
            "excerpt",
            "content",
            "category",
            "publisher",
            "tags",
            "featured_image",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        """
        Creates a new Article.

        Tags are M2M so they must be handled separately —
        we pop them from validated_data, create the article
        first, then set the tags using .set() which handles
        the M2M join table automatically.

        The author is injected by the view via:
            serializer.save(author=request.user)
        which adds it to validated_data before create() runs.
        """
        tags = validated_data.pop("tags", [])
        article = Article.objects.create(**validated_data)
        article.tags.set(tags)
        return article

    def update(self, instance, validated_data):
        """
        Updates an existing Article.

        Same tags pattern as create() — pop them out, update
        all other fields, then update the M2M relationship.
        .set() replaces the existing tags with the new list.
        """
        tags = validated_data.pop("tags", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if tags is not None:
            instance.tags.set(tags)
        return instance
