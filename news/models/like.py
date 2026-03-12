from django.db import models
from django.conf import settings


class Like(models.Model):
    """
    Represents a user liking an article.

    The unique_together constraint ensures a user can only like
    an article once. The like count on an article is derived by
    calling article.likes.count() — no denormalised counter field
    is needed since Django aggregates are efficient for this.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="likes",
        help_text="The user who liked this article.",
    )

    article = models.ForeignKey(
        "Article",
        on_delete=models.CASCADE,
        related_name="likes",
        help_text="The article that was liked.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the like was created.",
    )

    class Meta:
        unique_together = ("user", "article")
        ordering = ["-created_at"]
        verbose_name = "Like"
        verbose_name_plural = "Likes"

    def __str__(self):
        return f"{self.user.username} liked '{self.article.title}'"
