from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from news.models import (
    CustomUser,
    Publisher,
    Category,
    Tag,
    Article,
    Newsletter,
    ApprovalLog,
    Bookmark,
    Like,
    Comment,
)


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Admin configuration for CustomUser.

    Extends Django's built-in UserAdmin so that the password
    hashing, permission management, and group assignment panels
    are all preserved. We add role to the list display and
    include it in the fieldsets so it can be edited.
    """

    list_display = [
        "username",
        "email",
        "role",
        "is_staff",
        "is_active",
    ]
    list_filter = ["role", "is_staff", "is_active"]
    search_fields = ["username", "email"]
    fieldsets = UserAdmin.fieldsets + (
        ("Role", {"fields": ("role",)}),
    )


@admin.register(Publisher)
class PublisherAdmin(admin.ModelAdmin):
    """
    Admin configuration for Publisher.

    Displays the publisher name and counts of assigned editors
    and journalists. The M2M fields are shown with a horizontal
    filter widget to make selection easier when there are many users.
    """

    list_display = ["name", "website", "created_at"]
    search_fields = ["name"]
    filter_horizontal = ["editors", "journalists"]


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "created_at"]
    search_fields = ["name"]


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ["name", "created_at"]
    search_fields = ["name"]


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    """
    Admin configuration for Article.

    Provides filtering by status and category so editors can
    quickly find articles in a specific state. The tags M2M
    field uses a horizontal filter widget for easier selection.
    """

    list_display = [
        "title",
        "author",
        "category",
        "status",
        "created_at",
    ]
    list_filter = ["status", "category"]
    search_fields = ["title", "author__username"]
    filter_horizontal = ["tags"]


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = [
        "title",
        "author",
        "publisher",
        "status",
        "created_at",
    ]
    list_filter = ["status"]
    search_fields = ["title", "author__username"]
    filter_horizontal = ["articles"]


@admin.register(ApprovalLog)
class ApprovalLogAdmin(admin.ModelAdmin):
    list_display = [
        "approved_by",
        "article",
        "newsletter",
        "approved_at",
        "notified",
    ]
    list_filter = ["notified"]
    search_fields = ["approved_by__username"]


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ["user", "article", "created_at"]
    search_fields = ["user__username", "article__title"]


@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ["user", "article", "created_at"]
    search_fields = ["user__username", "article__title"]


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = [
        "user",
        "article",
        "newsletter",
        "created_at",
    ]
    search_fields = ["user__username", "content"]
