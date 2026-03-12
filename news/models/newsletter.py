from django.db import models
from django.conf import settings


class Newsletter(models.Model):
    """
    Represents a newsletter written by a journalist.

    A newsletter follows the exact same draft → pending → published
    workflow as Article. It is a curated collection of articles
    packaged together and sent to subscribers as a single edition.

    Like Article, a newsletter has an optional publisher — an
    independent journalist can publish a newsletter without one.
    Readers can subscribe to newsletters directly via the M2M
    subscribed_newsletters field on CustomUser.
    """

    class Status(models.TextChoices):
        """
        Valid status values for a newsletter.
        Identical to Article.Status — both models share the same
        three-stage editorial workflow.
        """

        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending Review"
        PUBLISHED = "published", "Published"

    title = models.CharField(
        max_length=255,
        help_text="The title of this newsletter edition.",
    )

    description = models.TextField(
        help_text=(
            "A short summary of what this newsletter edition covers."
        ),
    )

    # Same AUTH_USER_MODEL pattern as Article to avoid circular
    # imports. on_delete=PROTECT prevents deleting a journalist
    # who still has newsletters in the system.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="newsletters",
        help_text="The journalist who created this newsletter.",
    )

    # Publisher is optional — blank=True, null=True allows
    # independent journalists to publish without a publisher.
    # on_delete=SET_NULL means if a publisher is deleted, the
    # newsletter stays but loses its publisher reference.
    publisher = models.ForeignKey(
        "Publisher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="newsletters",
        help_text=(
            "The publisher this newsletter belongs to. Optional."
        ),
    )

    # Articles included in this newsletter edition.
    # M2M — a newsletter can contain many articles, and an article
    # can appear in many newsletters. blank=True allows an empty
    # newsletter to be saved as a draft before articles are added.
    articles = models.ManyToManyField(
        "Article",
        blank=True,
        related_name="newsletters",
        help_text="Articles included in this newsletter edition.",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text=(
            "The current stage of this newsletter in the workflow."
        ),
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when this newsletter was first created.",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when this newsletter was last updated.",
    )

    published_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when this newsletter was published.",
    )

    rejection_note = models.TextField(
        blank=True,
        default="",
        db_default="",
        help_text=(
            "Feedback from the editor when a newsletter "
            "is sent back for changes."
        ),
    )

    class Meta:
        verbose_name = "Newsletter"
        verbose_name_plural = "Newsletters"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def submit_for_review(self):
        """
        Moves the newsletter from 'draft' to 'pending'.

        Raises a ValueError if the newsletter is not currently a
        draft — you cannot submit a newsletter that is already
        pending or published.

        Saves the updated status to the database automatically.
        """
        if self.status != self.Status.DRAFT:
            raise ValueError(
                f"Cannot submit for review. "
                f"Current status is '{self.status}', "
                f"expected 'draft'."
            )
        self.status = self.Status.PENDING
        self.rejection_note = ""
        self.save()

    def reject(self, note=""):
        """
        Sends the newsletter back to Draft with an optional note
        from the editor explaining what needs to change.

        Clears any previous rejection note and replaces it with
        the new one. Only pending newsletters can be rejected.
        """
        if self.status != self.Status.PENDING:
            raise ValueError(
                f"Current status is '{self.status}', "
                "expected 'pending'.",
            )
        self.status = self.Status.DRAFT
        self.rejection_note = note
        self.save()

    def publish(self):
        """
        Moves the newsletter from 'pending' to 'published' and
        records the published_at timestamp.

        Raises a ValueError if the newsletter is not currently
        pending — a draft cannot be published directly.

        Saves the updated status and timestamp to the database.
        """
        if self.status != self.Status.PENDING:
            raise ValueError(
                f"Cannot publish. "
                f"Current status is '{self.status}', "
                f"expected 'pending'."
            )
        from django.utils import timezone

        self.status = self.Status.PUBLISHED
        self.published_at = timezone.now()
        self.save()

    def add_article(self, article):
        """
        Adds an article to this newsletter edition.

        Wraps the M2M .add() call in a named method to make
        the intent clear at the call site and to give us a
        single place to add any validation logic later — for
        example, only allowing published articles to be added.
        """
        self.articles.add(article)

    def remove_article(self, article):
        """
        Removes an article from this newsletter edition.

        Wraps the M2M .remove() call for the same reasons as
        add_article() — clarity and a single point of control.
        """
        self.articles.remove(article)

    def get_subscribers(self):
        """
        Returns a queryset of all users who should be notified
        when this newsletter is published.

        Subscribers are users who are directly subscribed to
        this newsletter via the subscribed_newsletters M2M field
        on CustomUser. The reverse relation is accessed via
        the related_name="subscribers" defined on that field.
        """
        return self.subscribers.all()
