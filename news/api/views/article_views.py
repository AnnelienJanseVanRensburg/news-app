from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from news.models import Article
from news.api.serializers import (
    ArticleSerializer,
    ArticleWriteSerializer,
)
from news.api.permissions import (
    IsJournalist,
    IsEditor,
    IsOwnerOrEditor,
)


class ArticleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Articles.

    list/retrieve  — any authenticated user
    create         — Journalist only
    update/destroy — owner (Journalist who wrote it) or Editor
    submit         — Journalist who owns it
    approve        — Editor only
    reject         — Editor only

    GET  /api/articles/          → list published articles
    GET  /api/articles/{id}/     → retrieve any article
    POST /api/articles/          → create (Journalist)
    PUT  /api/articles/{id}/     → update (owner or Editor)
    DELETE /api/articles/{id}/   → delete (owner or Editor)
    POST /api/articles/{id}/submit/  → submit for review
    POST /api/articles/{id}/approve/ → approve (Editor)
    POST /api/articles/{id}/reject/  → reject (Editor)
    """

    queryset = Article.objects.select_related(
        "author", "category", "publisher",
    ).prefetch_related("tags").order_by("-created_at")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return ArticleWriteSerializer
        return ArticleSerializer

    def get_permissions(self):
        if self.action == "create":
            return [IsAuthenticated(), IsJournalist()]
        if self.action in (
            "update", "partial_update", "destroy",
        ):
            return [IsAuthenticated(), IsOwnerOrEditor()]
        if self.action in ("approve", "reject"):
            return [IsAuthenticated(), IsEditor()]
        if self.action == "submit":
            return [IsAuthenticated(), IsOwnerOrEditor()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """
        For list, only return published articles unless the
        requester is a journalist (sees own articles) or an
        editor (sees all articles).
        """
        user = self.request.user
        qs = super().get_queryset()
        if self.action == "list":
            if user.role == "EDITOR":
                return qs
            if user.role == "JOURNALIST":
                return qs.filter(
                    status="published",
                ) | qs.filter(author=user)
            return qs.filter(status="published")
        return qs

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def get_object(self):
        obj = super().get_object()
        if self.action in (
            "update", "partial_update", "destroy", "submit",
        ):
            self.check_object_permissions(self.request, obj)
        return obj

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        """
        POST /api/articles/{id}/submit/
        Submits the article for editorial review.
        Only available when status is 'draft'.
        """
        article = self.get_object()
        try:
            article.submit_for_review()
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ArticleSerializer(article).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        """
        POST /api/articles/{id}/approve/
        Publishes the article. Editor only.
        Only available when status is 'pending'.
        """
        article = self.get_object()
        try:
            article.publish()
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ArticleSerializer(article).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        """
        POST /api/articles/{id}/reject/
        Returns article to draft with an optional note.
        Editor only. Accepts: {"note": "..."}
        """
        article = self.get_object()
        note = request.data.get("note", "")
        try:
            article.reject(note=note)
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            ArticleSerializer(article).data,
            status=status.HTTP_200_OK,
        )
