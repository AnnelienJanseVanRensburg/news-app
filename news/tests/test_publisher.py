from django.test import TestCase
from django.contrib.auth.models import Group
from news.models import Publisher, Category, CustomUser, Article


class PublisherCreationTest(TestCase):
    """Tests for creating Publisher objects and checking fields."""

    def test_publisher_created_successfully(self):
        """
        Basic smoke test — can we create a Publisher at all?
        We check both fields are stored correctly.
        """
        publisher = Publisher.objects.create(
            name="The Daily News",
            description="A national daily newspaper.",
        )
        self.assertEqual(publisher.name, "The Daily News")
        self.assertEqual(
            publisher.description, "A national daily newspaper."
        )

    def test_publisher_str_returns_name(self):
        """
        __str__() should return the publisher name.
        This is what appears in the Django admin panel and
        anywhere the object is rendered as a string.
        """
        publisher = Publisher.objects.create(
            name="Tech Weekly",
            description="A weekly tech publication.",
        )
        self.assertEqual(str(publisher), "Tech Weekly")


class PublisherRelationshipTest(TestCase):
    """Tests for Publisher M2M relationships with CustomUser."""

    def setUp(self):
        """
        We need editors and journalists to test the M2M fields.
        Groups are created first so the post_save signal on
        CustomUser can assign users to the correct group.
        """
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.publisher = Publisher.objects.create(
            name="The Morning Post",
            description="A morning newspaper.",
        )
        self.editor = CustomUser.objects.create_user(
            username="editor1",
            email="editor1@example.com",
            password="password123",
            role="EDITOR",
        )
        self.journalist = CustomUser.objects.create_user(
            username="journalist1",
            email="journalist1@example.com",
            password="password123",
            role="JOURNALIST",
        )

    def test_editor_can_be_added_to_publisher(self):
        """
        editors is a M2M field on Publisher pointing to CustomUser.
        After calling .add(), the editor should appear in the
        publisher's editors queryset.
        """
        self.publisher.editors.add(self.editor)
        self.assertIn(self.editor, self.publisher.editors.all())

    def test_journalist_can_be_added_to_publisher(self):
        """
        Same pattern as editors but for the journalists M2M field.
        """
        self.publisher.journalists.add(self.journalist)
        self.assertIn(
            self.journalist, self.publisher.journalists.all()
        )

    def test_publisher_can_have_multiple_journalists(self):
        """
        A publisher can employ many journalists.
        We create a second journalist, add both, and confirm
        the count is 2.
        """
        journalist2 = CustomUser.objects.create_user(
            username="journalist2",
            email="journalist2@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.publisher.journalists.add(self.journalist, journalist2)
        self.assertEqual(self.publisher.journalists.count(), 2)


class PublisherGetArticlesTest(TestCase):
    """Tests for the Publisher.get_articles() method."""

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.publisher = Publisher.objects.create(
            name="Sports Gazette",
            description="All things sport.",
        )
        self.other_publisher = Publisher.objects.create(
            name="Finance Today",
            description="Business and finance.",
        )
        self.journalist = CustomUser.objects.create_user(
            username="journalist3",
            email="journalist3@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.category, _ = Category.objects.get_or_create(
            name="Uncategorised",
            defaults={"description": "Default category"},
        )

    def test_get_articles_returns_only_publisher_articles(self):
        """
        get_articles() should return only articles belonging
        to this publisher, not articles from other publishers
        or independent articles.
        We create one article for our publisher and one for
        another, then confirm get_articles() only returns one.
        """
        Article.objects.create(
            title="Our Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
            publisher=self.publisher,
        )
        Article.objects.create(
            title="Other Publisher Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
            publisher=self.other_publisher,
        )
        articles = self.publisher.get_articles()
        self.assertEqual(articles.count(), 1)
        self.assertEqual(articles.first().title, "Our Article")
