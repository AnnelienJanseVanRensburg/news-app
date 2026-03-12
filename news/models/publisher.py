from django.db import models


class Publisher(models.Model):
    """
    Represents a news publishing organisation.

    A Publisher is an organisation that employs journalists and
    editors. Articles and newsletters can be published under a
    publisher's name. A publisher has many journalists and editors
    as M2M relationships, and readers can subscribe to publishers
    to receive notifications when new content is published.

    Note: subscribed users (readers) are accessed via the reverse
    relation defined on CustomUser:
        publisher.subscribers.all()
    """

    name = models.CharField(
        max_length=255,
        unique=True,
        help_text="The name of the publishing organisation.",
    )

    description = models.TextField(
        blank=True,
        help_text="A short description of the publisher.",
    )

    logo = models.ImageField(
        upload_to="publishers/logos/",
        blank=True,
        null=True,
        help_text="Optional logo image for the publisher.",
    )

    website = models.URLField(
        blank=True,
        help_text="Optional link to the publisher's website.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when this publisher was created.",
    )

    # Editors who manage content for this publisher.
    # String reference to CustomUser avoids a circular import
    # since CustomUser also references Publisher via M2M.
    # related_name="publisher_editor_of" lets us do:
    #     editor.publisher_editor_of.all()
    # to get all publishers that editor manages.
    editors = models.ManyToManyField(
        "CustomUser",
        blank=True,
        related_name="publisher_editor_of",
        help_text="Editors who manage this publisher's content.",
    )

    # Journalists who write content for this publisher.
    # related_name="publisher_journalist_of" lets us do:
    #     journalist.publisher_journalist_of.all()
    # to get all publishers that journalist writes for.
    journalists = models.ManyToManyField(
        "CustomUser",
        blank=True,
        related_name="publisher_journalist_of",
        help_text="Journalists who write for this publisher.",
    )

    class Meta:
        verbose_name = "Publisher"
        verbose_name_plural = "Publishers"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_articles(self):
        """
        Returns all articles published under this publisher.

        We set related_name="articles" on the Article FK so we can write
        the more readable self.articles.all() here instead.
        """
        return self.articles.all()

    def get_newsletters(self):
        """
        Returns all newsletters published under this publisher.

        Same pattern as get_articles() — relies on the reverse FK
        relation with related_name="newsletters" on Newsletter.
        """
        return self.newsletters.all()
