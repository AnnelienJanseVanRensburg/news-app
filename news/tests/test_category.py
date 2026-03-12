from django.test import TestCase
from django.contrib.auth.models import Group
from django.db import IntegrityError
from news.models import Category, CustomUser, Article


class CategoryCreationTest(TestCase):
    """Tests for creating Category objects and checking fields."""

    def test_category_created_successfully(self):
        """
        Basic smoke test — can we create a Category at all?
        Technology is seeded by migration 0003 so we use
        get_or_create to avoid an IntegrityError on the name
        unique constraint.
        """
        category, _ = Category.objects.get_or_create(
            name="Technology",
            defaults={"description": "Articles about technology."},
        )
        self.assertEqual(category.name, "Technology")

    def test_category_str_returns_name(self):
        """
        __str__() should return the category name.
        Politics is seeded by migration 0003 so we use
        get_or_create to avoid a duplicate name error.
        """
        category, _ = Category.objects.get_or_create(
            name="Politics",
            defaults={"description": "Political news."},
        )
        self.assertEqual(str(category), "Politics")

    def test_category_name_must_be_unique(self):
        """
        Two categories cannot share the same name.
        name is defined with unique=True on the model.
        We expect an IntegrityError on the second create.
        Sport is not a seeded preset name so create() is safe here.
        """
        Category.objects.create(
            name="Sport",
            description="Sports news.",
        )
        with self.assertRaises(IntegrityError):
            Category.objects.create(
                name="Sport",
                description="More sports news.",
            )


class CategoryGetArticlesTest(TestCase):
    """Tests for the Category.get_articles() method."""

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.journalist = CustomUser.objects.create_user(
            username="journalist1",
            email="journalist1@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.technology, _ = Category.objects.get_or_create(
            name="Technology",
            defaults={"description": "Tech articles."},
        )
        self.sport, _ = Category.objects.get_or_create(
            name="Sport",
            defaults={"description": "Sport articles."},
        )

    def test_get_articles_returns_only_category_articles(self):
        """
        get_articles() should return only articles in this category.
        We create one tech article and one sport article, then
        confirm each category's get_articles() returns only one.
        """
        Article.objects.create(
            title="Tech Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.technology,
        )
        Article.objects.create(
            title="Sport Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.sport,
        )
        tech_articles = self.technology.get_articles()
        self.assertEqual(tech_articles.count(), 1)
        self.assertEqual(tech_articles.first().title, "Tech Article")

    def test_deleting_category_does_not_delete_articles(self):
        """
        If a category is deleted, its articles should NOT be deleted.
        Instead they should fall back to the Uncategorised category.
        This is controlled by on_delete=SET_DEFAULT on the FK.
        We confirm the article still exists after deleting the
        category and that it now belongs to Uncategorised.
        """
        uncategorised, _ = Category.objects.get_or_create(
            name="Uncategorised",
            defaults={"description": "Default category"},
        )
        article = Article.objects.create(
            title="Orphaned Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.technology,
        )
        self.technology.delete()
        article.refresh_from_db()
        self.assertTrue(
            Article.objects.filter(pk=article.pk).exists()
        )
        self.assertEqual(article.category.pk, uncategorised.pk)
