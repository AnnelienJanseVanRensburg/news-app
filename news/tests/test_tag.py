from django.test import TestCase
from django.contrib.auth.models import Group
from django.db import IntegrityError
from news.models import Tag, CustomUser, Article, Category


class TagCreationTest(TestCase):
    """Tests for creating Tag objects and checking fields."""

    def test_tag_created_successfully(self):
        """
        Basic smoke test — can we create a Tag at all?
        Tag only has a name field so this is straightforward.
        """
        tag = Tag.objects.create(name="Django")
        self.assertEqual(tag.name, "Django")

    def test_tag_str_returns_name(self):
        """
        __str__() should return the tag name.
        This is what appears in the Django admin panel and
        anywhere the object is rendered as a string.
        """
        tag = Tag.objects.create(name="Python")
        self.assertEqual(str(tag), "Python")

    def test_tag_name_must_be_unique(self):
        """
        Two tags cannot share the same name.
        name is defined with unique=True on the model.
        We expect an IntegrityError on the second create.
        """
        Tag.objects.create(name="API")
        with self.assertRaises(IntegrityError):
            Tag.objects.create(name="API")


class TagGetArticlesTest(TestCase):
    """Tests for the Tag.get_articles() method."""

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
        self.category, _ = Category.objects.get_or_create(
            name="Uncategorised",
            defaults={"description": "Default category"},
        )
        self.django_tag = Tag.objects.create(name="Django")
        self.python_tag = Tag.objects.create(name="Python")

    def test_get_articles_returns_only_tagged_articles(self):
        """
        get_articles() should return only articles that have
        this tag assigned. We create one article tagged with
        Django and one tagged with Python, then confirm
        get_articles() on the Django tag returns only one.
        """
        django_article = Article.objects.create(
            title="Django Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )
        python_article = Article.objects.create(
            title="Python Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )
        django_article.tags.add(self.django_tag)
        python_article.tags.add(self.python_tag)

        django_articles = self.django_tag.get_articles()
        self.assertEqual(django_articles.count(), 1)
        self.assertEqual(
            django_articles.first().title, "Django Article"
        )

    def test_deleting_tag_does_not_delete_articles(self):
        """
        Tags are M2M — deleting a tag only removes the relationship,
        not the article itself. The article should still exist in
        the database after the tag is deleted.
        """
        article = Article.objects.create(
            title="Tagged Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )
        article.tags.add(self.django_tag)
        self.django_tag.delete()
        self.assertTrue(
            Article.objects.filter(pk=article.pk).exists()
        )
