from django.db import models
from django.conf import settings


class Bookmark(models.Model):
    """
    Represents a user bookmarking an article to read later.

    The unique_together constraint ensures a user can only bookmark
    the same article once. The related_name "bookmarks" on the user
    FK allows us to do user.bookmarks.all() to get all bookmarks
    for a user.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookmarks",
        help_text="The user who bookmarked this article.",
    )

    article = models.ForeignKey(
        "Article",
        on_delete=models.CASCADE,
        related_name="bookmarks",
        help_text="The article that was bookmarked.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the bookmark was created.",
    )

    class Meta:
        unique_together = ("user", "article")
        ordering = ["-created_at"]
        verbose_name = "Bookmark"
        verbose_name_plural = "Bookmarks"

    def __str__(self):
        return f"{self.user.username} bookmarked '{self.article.title}'"
