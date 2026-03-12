from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from news.models import Publisher, Category, Tag
from news.api.serializers import (
    PublisherSerializer,
    CategorySerializer,
    TagSerializer,
)
from news.api.permissions import IsEditorOrReadOnly


class PublisherViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Publishers.

    GET  /api/publishers/       → list all publishers
    GET  /api/publishers/{id}/  → retrieve a publisher
    POST /api/publishers/       → create (Editor only)
    PUT  /api/publishers/{id}/  → update (Editor only)
    DELETE /api/publishers/{id}/→ delete (Editor only)
    """

    queryset = Publisher.objects.order_by("name")
    serializer_class = PublisherSerializer
    permission_classes = [IsAuthenticated, IsEditorOrReadOnly]


class CategoryViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Categories.

    GET  /api/categories/       → list all categories
    GET  /api/categories/{id}/  → retrieve a category
    POST /api/categories/       → create (Editor only)
    PUT  /api/categories/{id}/  → update (Editor only)
    DELETE /api/categories/{id}/→ delete (Editor only)
    """

    queryset = Category.objects.order_by("name")
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated, IsEditorOrReadOnly]


class TagViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Tags.

    GET  /api/tags/       → list all tags
    GET  /api/tags/{id}/  → retrieve a tag
    POST /api/tags/       → create (Editor only)
    PUT  /api/tags/{id}/  → update (Editor only)
    DELETE /api/tags/{id}/→ delete (Editor only)
    """

    queryset = Tag.objects.order_by("name")
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated, IsEditorOrReadOnly]
