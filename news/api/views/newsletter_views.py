from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from news.models import Newsletter
from news.api.serializers import (
    NewsletterSerializer,
    NewsletterWriteSerializer,
)
from news.api.permissions import (
    IsJournalist,
    IsEditor,
    IsOwnerOrEditor,
)


class NewsletterViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Newsletters.

    list/retrieve  — any authenticated user
    create         — Journalist only
    update/destroy — owner or Editor
    submit         — owner or Editor
    approve        — Editor only
    reject         — Editor only

    GET  /api/newsletters/              → list
    GET  /api/newsletters/{id}/         → retrieve
    POST /api/newsletters/              → create (Journalist)
    PUT  /api/newsletters/{id}/         → update (owner/Editor)
    DELETE /api/newsletters/{id}/       → delete (owner/Editor)
    POST /api/newsletters/{id}/submit/  → submit for review
    POST /api/newsletters/{id}/approve/ → approve (Editor)
    POST /api/newsletters/{id}/reject/  → reject (Editor)
    """

    queryset = Newsletter.objects.select_related(
        "author", "publisher",
    ).prefetch_related("articles").order_by("-created_at")

    def get_serializer_class(self):
        if self.action in ("create", "update", "partial_update"):
            return NewsletterWriteSerializer
        return NewsletterSerializer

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
        newsletter = self.get_object()
        try:
            newsletter.submit_for_review()
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            NewsletterSerializer(newsletter).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        newsletter = self.get_object()
        try:
            newsletter.publish()
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            NewsletterSerializer(newsletter).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        newsletter = self.get_object()
        note = request.data.get("note", "")
        try:
            newsletter.reject(note=note)
        except ValueError as exc:
            return Response(
                {"error": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            NewsletterSerializer(newsletter).data,
            status=status.HTTP_200_OK,
        )
