from django.db import models


class Category(models.Model):
    """
    Represents a content category for articles.

    Every article must belong to exactly one category. If no
    category is chosen, the article falls back to 'Uncategorised'
    which is auto-created by a data migration on first setup —
    the same pattern Django uses for the default auth Groups.

    Categories are not deleted casually — if a category is deleted,
    its articles fall back to 'Uncategorised' via SET_DEFAULT on
    the Article FK, so no article is ever left without a category.
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="The name of the category. Must be unique.",
    )

    description = models.TextField(
        blank=True,
        help_text="A short description of what this category covers.",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp when this category was created.",
    )

    class Meta:
        verbose_name = "Category"
        verbose_name_plural = "Categories"
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_articles(self):
        """
        Returns all articles belonging to this category.

        Relies on the reverse FK relation created when Article
        defines its category field with related_name="articles".
        This gives us the clean self.articles.all() call here
        rather than the default self.article_set.all().
        """
        return self.articles.all()
