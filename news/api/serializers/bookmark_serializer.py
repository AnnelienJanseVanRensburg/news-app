from rest_framework import serializers
from news.models import Bookmark
from .article_serializer import ArticleSerializer


class BookmarkSerializer(serializers.ModelSerializer):
    """
    Serializer for reading Bookmark data.

    Nests the full article object so the API response is
    self-contained — the client gets the bookmarked article's
    title, category, author and excerpt without a second request.

    user is always set from the authenticated request in the
    view, so it is read-only here and never accepted from the
    request body.

    article is nested for reads. For creating a bookmark the
    client posts to the toggle_bookmark endpoint directly, so
    no write serializer is needed.
    """

    article = ArticleSerializer(read_only=True)
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Bookmark
        fields = ["id", "user", "article", "created_at"]
        read_only_fields = ["id", "user", "created_at"]
