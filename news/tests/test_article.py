from django.test import TestCase
from django.contrib.auth.models import Group
from news.models import Article, CustomUser, Category, Tag, Publisher


class ArticleCreationTest(TestCase):
    """Tests for creating Article objects and checking field defaults."""

    def setUp(self):
        """
        Every test in this file needs at minimum an author and a
        category. We also create the Groups because CustomUser's
        post_save signal assigns users to groups automatically.
        """
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.journalist = CustomUser.objects.create_user(
            username="journalist1",
            email="journalist1@example.com",
            password="password123",
            role="JOURNALIST",
        )

        # Uncategorised is created by the data migration before
        # tests run. We use get_or_create to avoid a duplicate
        # key error when the migration has already inserted it.
        self.uncategorised, _ = Category.objects.get_or_create(
            name="Uncategorised",
            defaults={"description": "Default category"},
        )

    def test_article_created_successfully(self):
        """
        Basic smoke test — can we create an Article at all?
        We check the title is stored correctly.
        """
        article = Article.objects.create(
            title="My First Article",
            excerpt="A short summary.",
            content="Full article content goes here.",
            author=self.journalist,
            category=self.uncategorised,
        )
        self.assertEqual(article.title, "My First Article")

    def test_default_status_is_draft(self):
        """
        When no status is provided, the article should default
        to 'draft'. This is set by default='draft' on the CharField.
        A journalist always starts writing before submitting.
        """
        article = Article.objects.create(
            title="Draft Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
            category=self.uncategorised,
        )
        self.assertEqual(article.status, "draft")

    def test_featured_image_has_default(self):
        """
        If no image is uploaded, featured_image should fall back
        to the placeholder path we defined on the ImageField.
        This ensures articles never render a broken image tag.
        """
        article = Article.objects.create(
            title="No Image Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
            category=self.uncategorised,
        )
        self.assertEqual(
            article.featured_image, "defaults/placeholder.jpg"
        )

    def test_category_defaults_to_uncategorised(self):
        """
        If a journalist does not pick a category, the article
        should automatically belong to 'Uncategorised'.
        We verify by checking the category name on the saved article.
        """
        article = Article.objects.create(
            title="Uncategorised Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
        )
        self.assertEqual(article.category.name, "Uncategorised")

    def test_article_str_returns_title(self):
        """
        __str__() should return the article title.
        This is what Django displays in the admin panel and
        in any place where the object is converted to a string.
        """
        article = Article.objects.create(
            title="String Test Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
            category=self.uncategorised,
        )
        self.assertEqual(str(article), "String Test Article")


class ArticleStatusWorkflowTest(TestCase):
    """
    Tests for the draft → pending → published status workflow.
    These are the most important business logic tests in the app.
    """

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.journalist = CustomUser.objects.create_user(
            username="journalist2",
            email="journalist2@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.editor = CustomUser.objects.create_user(
            username="editor1",
            email="editor1@example.com",
            password="password123",
            role="EDITOR",
        )
        self.category, _ = Category.objects.get_or_create(
            name="Uncategorised",
            defaults={"description": "Default category"},
        )
        self.article = Article.objects.create(
            title="Workflow Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
            category=self.category,
        )

    def test_submit_for_review_changes_status_to_pending(self):
        """
        submit_for_review() should move the article from
        'draft' to 'pending'. After calling it, we refresh
        the object from the database to confirm the change
        was actually saved, not just set in memory.
        """
        self.article.submit_for_review()
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, "pending")

    def test_publish_changes_status_to_published(self):
        """
        publish() should move the article from 'pending'
        to 'published'. We first submit for review to get
        it into the correct state before calling publish().
        """
        self.article.submit_for_review()
        self.article.publish()
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, "published")

    def test_draft_cannot_be_published_directly(self):
        """
        An article in 'draft' status should NOT be publishable
        directly — it must go through 'pending' first.
        publish() should raise a ValueError if the article
        is still a draft, enforcing the workflow rule.
        """
        with self.assertRaises(ValueError):
            self.article.publish()

    def test_submit_for_review_fails_if_already_pending(self):
        """
        Calling submit_for_review() on an already pending article
        should raise a ValueError. You cannot submit the same
        article for review twice.
        """
        self.article.submit_for_review()
        with self.assertRaises(ValueError):
            self.article.submit_for_review()


class ArticleRelationshipTest(TestCase):
    """Tests for Article FK and M2M relationships."""

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.journalist = CustomUser.objects.create_user(
            username="journalist3",
            email="journalist3@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.category, _ = Category.objects.get_or_create(
            name="Technology",
            defaults={"description": "Tech articles"},
        )
        self.publisher = Publisher.objects.create(
            name="Tech Daily",
            description="A technology publisher",
        )
        self.article = Article.objects.create(
            title="Relationship Article",
            excerpt="A short summary.",
            content="Some content.",
            author=self.journalist,
            category=self.category,
        )

    def test_article_has_correct_author(self):
        """
        The article's author FK should point to the journalist
        we created. We compare primary keys to avoid any
        potential object identity issues.
        """
        self.assertEqual(self.article.author.pk, self.journalist.pk)

    def test_article_belongs_to_category(self):
        """
        The article's category FK should point to the category
        we assigned it to.
        """
        self.assertEqual(self.article.category.pk, self.category.pk)

    def test_article_can_have_tags(self):
        """
        Tags are M2M — an article can have multiple tags.
        We create two tags, add them both, then confirm
        the count is 2 and both are present.
        """
        tag1 = Tag.objects.create(name="Django")
        tag2 = Tag.objects.create(name="Python")
        self.article.tags.add(tag1, tag2)
        self.assertEqual(self.article.tags.count(), 2)
        self.assertIn(tag1, self.article.tags.all())
        self.assertIn(tag2, self.article.tags.all())

    def test_article_can_belong_to_publisher(self):
        """
        The publisher FK is nullable — an article does not have
        to belong to a publisher. Here we assign one and confirm
        the relationship is stored correctly.
        """
        self.article.publisher = self.publisher
        self.article.save()
        self.article.refresh_from_db()
        self.assertEqual(self.article.publisher.pk, self.publisher.pk)

    def test_article_publisher_can_be_null(self):
        """
        An independent journalist's article has no publisher.
        The publisher field should be None (null) by default.
        """
        self.assertIsNone(self.article.publisher)
