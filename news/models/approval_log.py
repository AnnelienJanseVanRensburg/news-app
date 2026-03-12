from django.db import models
from django.conf import settings


class ApprovalLog(models.Model):
    """
    Records every approval action performed by an editor.

    A single ApprovalLog entry is created each time an editor
    approves either an article or a newsletter. The content_type
    field indicates which kind of content was approved, and
    exactly one of the article or newsletter FK fields will be
    set — the other will always be None.

    This model also tracks whether subscribers have been notified
    after the approval, via the notified boolean field. The
    notification step (sending emails) updates this to True once
    it completes successfully.

    The log is append-only — entries are never updated or deleted.
    They form an audit trail of all editorial decisions.
    """

    class ContentType(models.TextChoices):
        """
        Valid content types that can be logged.
        We use TextChoices to keep the valid values explicit and
        avoid magic strings at the call site.
        """

        ARTICLE = "article", "Article"
        NEWSLETTER = "newsletter", "Newsletter"

    content_type = models.CharField(
        max_length=20,
        choices=ContentType.choices,
        help_text="Whether this log entry is for an article or newsletter.",
    )

    # Nullable FK to Article — set when content_type is 'article',
    # None when content_type is 'newsletter'.
    # on_delete=SET_NULL means if the article is deleted, the log
    # entry is kept for audit purposes but loses the reference.
    article = models.ForeignKey(
        "Article",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_logs",
        help_text="The article that was approved. Null if newsletter.",
    )

    # Nullable FK to Newsletter — set when content_type is
    # 'newsletter', None when content_type is 'article'.
    newsletter = models.ForeignKey(
        "Newsletter",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approval_logs",
        help_text="The newsletter that was approved. Null if article.",
    )

    # The editor who performed the approval.
    # on_delete=PROTECT prevents deleting an editor who has
    # approval records — the audit trail must remain intact.
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="approval_logs",
        help_text="The editor who approved this content.",
    )

    # auto_now_add=True sets this field automatically to the
    # current timestamp when the record is first created.
    # It cannot be set manually — Django manages it entirely.
    approved_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when the approval was recorded.",
    )

    # Tracks whether subscribers have been notified about this
    # approval. Set to True by the notification service after
    # emails are sent successfully. Defaults to False so we can
    # detect and retry failed notification attempts.
    notified = models.BooleanField(
        default=False,
        help_text=(
            "True once email notifications have been sent "
            "to subscribers for this approval."
        ),
    )

    class Meta:
        verbose_name = "Approval Log"
        verbose_name_plural = "Approval Logs"
        ordering = ["-approved_at"]

    def __str__(self):
        """
        Returns a human-readable summary of this log entry.

        Examples:
            "Article approved by editor1 on 2024-03-01 14:32"
            "Newsletter approved by editor2 on 2024-03-02 09:15"
        """
        timestamp = self.approved_at.strftime("%Y-%m-%d %H:%M")
        return (
            f"{self.get_content_type_display()} approved by "
            f"{self.approved_by.username} on {timestamp}"
        )

    @classmethod
    def log_approval(cls, content_type, obj, approved_by):
        """
        Class method that creates a new ApprovalLog entry.

        Using a class method here rather than calling
        ApprovalLog.objects.create() directly at the call site
        gives us one place to handle the article/newsletter FK
        assignment logic — the caller just passes the object
        and the method figures out which FK field to set.

        Args:
            content_type (str): "article" or "newsletter"
            obj (Article|Newsletter): the content being approved
            approved_by (CustomUser): the editor approving it

        Returns:
            ApprovalLog: the newly created log entry

        Raises:
            ValueError: if content_type is not a valid choice

        Example:
            ApprovalLog.log_approval(
                content_type="article",
                obj=article,
                approved_by=editor,
            )
        """
        if content_type == cls.ContentType.ARTICLE:
            return cls.objects.create(
                content_type=content_type,
                article=obj,
                approved_by=approved_by,
            )
        elif content_type == cls.ContentType.NEWSLETTER:
            return cls.objects.create(
                content_type=content_type,
                newsletter=obj,
                approved_by=approved_by,
            )
        else:
            raise ValueError(
                f"Invalid content_type '{content_type}'. "
                f"Expected 'article' or 'newsletter'."
            )
