from django.db import models
from django.conf import settings


class Comment(models.Model):
    """
    Represents a comment left by a user on an article or newsletter.

    Only one of article or newsletter should be set per comment —
    the clean() method enforces this at the form level. At the
    database level both are nullable so either can be set.

    Comments are ordered oldest first so the conversation reads
    naturally from top to bottom.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="comments",
        help_text="The user who left the comment.",
    )

    article = models.ForeignKey(
        "Article",
        on_delete=models.CASCADE,
        related_name="comments",
        null=True,
        blank=True,
        help_text="The article this comment belongs to, if any.",
    )

    newsletter = models.ForeignKey(
        "Newsletter",
        on_delete=models.CASCADE,
        related_name="comments",
        null=True,
        blank=True,
        help_text="The newsletter this comment belongs to, if any.",
    )

    content = models.TextField(
        help_text="The text content of the comment.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the comment was posted.",
    )

    class Meta:
        ordering = ["created_at"]
        verbose_name = "Comment"
        verbose_name_plural = "Comments"

    def __str__(self):
        target = self.article or self.newsletter
        return f"{self.user.username} on '{target}'"

    def clean(self):
        from django.core.exceptions import ValidationError
        if not self.article and not self.newsletter:
            raise ValidationError(
                "A comment must belong to either an article or a newsletter."
            )
        if self.article and self.newsletter:
            raise ValidationError(
                "A comment cannot belong to both an article and a newsletter."
            )
