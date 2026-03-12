from rest_framework import serializers
from news.models import Newsletter
from .user_serializer import UserSerializer
from .article_serializer import ArticleSerializer


class NewsletterSerializer(serializers.ModelSerializer):
    """
    Serializer for reading Newsletter data (list and retrieve).

    Nests the full author object and a summary of included
    articles. Like ArticleSerializer, this is the read-only
    version — write operations use NewsletterWriteSerializer.
    """

    author = UserSerializer(read_only=True)
    articles = ArticleSerializer(many=True, read_only=True)
    status_display = serializers.SerializerMethodField()
    article_count = serializers.SerializerMethodField()

    class Meta:
        model = Newsletter
        fields = [
            "id",
            "title",
            "description",
            "author",
            "publisher",
            "articles",
            "article_count",
            "status",
            "status_display",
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

    def get_article_count(self, obj):
        """
        Returns the number of articles in this newsletter.
        """
        return obj.articles.count()


class NewsletterWriteSerializer(serializers.ModelSerializer):
    """
    Serializer for creating and updating Newsletter data.

    Accepts articles as a list of integer IDs. The author
    is always set to the authenticated user in the view's
    perform_create() method, never accepted from the request.
    """

    articles = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Newsletter.articles.field.related_model.objects.all(),
        required=False,
    )

    class Meta:
        model = Newsletter
        fields = [
            "id",
            "title",
            "description",
            "publisher",
            "articles",
        ]
        read_only_fields = ["id"]

    def create(self, validated_data):
        """
        Creates a new Newsletter.

        Articles are M2M so we pop them out, create the
        newsletter first, then set the articles using .set().
        The author is injected by the view via:
            serializer.save(author=request.user)
        """
        articles = validated_data.pop("articles", [])
        newsletter = Newsletter.objects.create(**validated_data)
        newsletter.articles.set(articles)
        return newsletter

    def update(self, instance, validated_data):
        """
        Updates an existing Newsletter.
        """
        articles = validated_data.pop("articles", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if articles is not None:
            instance.articles.set(articles)
        return instance
