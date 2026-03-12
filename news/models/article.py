from django.db import models
from django.conf import settings


class Article(models.Model):
    """
    Represents a news article written by a journalist.

    An article goes through a three-stage workflow:
        draft → pending → published

    A journalist writes and saves a draft, then submits it for
    review. An editor then reviews and either approves (publishes)
    or rejects it. The status field enforces this workflow via
    the submit_for_review() and publish() methods, both of which
    raise a ValueError if called out of order.

    Every article must have an author and a category. The category
    defaults to 'Uncategorised' if none is chosen. The publisher
    is optional — independent journalists do not belong to one.
    """

    class Status(models.TextChoices):
        """
        Valid status values for an article.
        Using TextChoices keeps the valid states explicit and
        avoids magic strings scattered across the codebase.
        """

        DRAFT = "draft", "Draft"
        PENDING = "pending", "Pending Review"
        PUBLISHED = "published", "Published"

    title = models.CharField(
        max_length=255,
        help_text="The headline of the article.",
    )

    excerpt = models.TextField(
        blank=True,
        default="",
        db_default="",
        help_text=(
            "A short summary shown in article listings and previews."
        ),
    )

    content = models.TextField(
        help_text="The full body content of the article.",
    )

    # We use settings.AUTH_USER_MODEL rather than importing
    # CustomUser directly. This is the recommended Django pattern
    # for FKs to the user model — it avoids circular imports and
    # works correctly even if AUTH_USER_MODEL is changed later.
    # on_delete=PROTECT prevents accidental deletion of a journalist
    # who still has articles in the system.
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="articles",
        help_text="The journalist who wrote this article.",
    )

    # on_delete=SET_DEFAULT means if a category is deleted,
    # articles fall back to 'Uncategorised' automatically.
    # default=1 assumes 'Uncategorised' is always PK=1, created
    # first by the data migration. This is the same approach
    # Django uses for its own default Group assignments.
    category = models.ForeignKey(
        "Category",
        on_delete=models.SET_DEFAULT,
        default=1,
        related_name="articles",
        help_text="The category this article belongs to.",
    )

    # Publisher is optional — blank=True, null=True allows
    # independent journalists to publish without a publisher.
    # on_delete=SET_NULL means if a publisher is deleted, the
    # article stays but loses its publisher reference.
    publisher = models.ForeignKey(
        "Publisher",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="articles",
        help_text="The publisher this article belongs to. Optional.",
    )

    # Tags are M2M — an article can have many tags, and a tag
    # can belong to many articles. blank=True allows untagged
    # articles. related_name="tagged_articles" avoids a clash
    # with Category's related_name="articles" on this same model.
    tags = models.ManyToManyField(
        "Tag",
        blank=True,
        related_name="tagged_articles",
        help_text="Keywords associated with this article.",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text="The current stage of this article in the workflow.",
    )
    rejection_note = models.TextField(
        blank=True,
        default="",
        db_default="",
        help_text=(
            "Feedback from the editor when an article is sent "
            "back for changes."
        ),
    )

    # upload_to sets the subfolder inside MEDIA_ROOT.
    # default sets the placeholder shown when no image is uploaded.
    # The 16:9 aspect ratio constraint is enforced in the form
    # validator, not at the database level.
    featured_image = models.ImageField(
        upload_to="articles/images/",
        default="defaults/placeholder.jpg",
        blank=True,
        help_text="Featured image. Recommended aspect ratio 16:9.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when this article was first created.",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="Timestamp when this article was last updated.",
    )

    published_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp when this article was published.",
    )

    class Meta:
        verbose_name = "Article"
        verbose_name_plural = "Articles"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def submit_for_review(self):
        """
        Moves the article from 'draft' to 'pending'.

        Raises a ValueError if the article is not currently a
        draft — you cannot submit an article that is already
        pending or published. This enforces the workflow rule
        that each stage can only be entered once.

        Saves the updated status to the database automatically.
        """
        if self.status != self.Status.DRAFT:
            raise ValueError(
                f"Cannot submit for review. "
                f"Current status is '{self.status}', expected 'draft'."
            )
        self.status = self.Status.PENDING
        self.rejection_note = ""
        self.save()

    def reject(self, note=""):
        """
        Sends the article back to Draft with an optional note
        from the editor explaining what needs to change.

        Clears any previous rejection note and replaces it with
        the new one. Only pending articles can be rejected.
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
        Moves the article from 'pending' to 'published' and
        records the published_at timestamp.

        Raises a ValueError if the article is not currently
        pending — a draft cannot be published directly and a
        published article cannot be published again.

        Saves the updated status and timestamp to the database.
        """
        if self.status != self.Status.PENDING:
            raise ValueError(
                f"Cannot publish. "
                f"Current status is '{self.status}', expected 'pending'."
            )
        from django.utils import timezone

        self.status = self.Status.PUBLISHED
        self.published_at = timezone.now()
        self.save()

    def get_subscribers(self):
        """
        Returns a queryset of all users who should be notified
        when this article is published.

        Subscribers are users who follow:
          - the article's author (journalist)
          - the article's publisher (if it has one)

        We use a union of two querysets and call distinct() to
        ensure no user appears twice if they follow both the
        author and the publisher.
        """
        author_subscribers = self.author.followers.all()

        if self.publisher:
            publisher_subscribers = (
                self.publisher.subscribers.all()
            )
            return (
                author_subscribers | publisher_subscribers
            ).distinct()

        return author_subscribers
