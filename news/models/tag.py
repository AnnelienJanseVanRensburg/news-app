from django.db import models


class Tag(models.Model):
    """
    Represents a keyword tag that can be applied to articles.

    Tags are freeform labels that allow readers to find related
    content across different categories. Unlike categories, an
    article can have many tags. Tags are M2M on the Article model,
    so deleting a tag only removes the relationship — it never
    cascades to delete the articles themselves.

    Examples: "Django", "Climate", "Weather 2024", "Opinion"
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="The tag label. Must be unique.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when this tag was created.",
    )

    class Meta:
        verbose_name = "Tag"
        verbose_name_plural = "Tags"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_articles(self):
        """
        Returns all articles that have this tag assigned.

        Relies on the reverse M2M relation created when Article
        defines its tags field with related_name="tagged_articles".
        We use "tagged_articles" here rather than "articles" to
        avoid a naming clash with the Category reverse relation
        which also uses related_name="articles".
        """
        return self.tagged_articles.all()
