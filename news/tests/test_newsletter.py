from django.test import TestCase
from django.contrib.auth.models import Group
from news.models import Newsletter, CustomUser, Article, Category


class NewsletterCreationTest(TestCase):
    """Tests for creating Newsletter objects and checking fields."""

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

    def test_newsletter_created_successfully(self):
        """
        Basic smoke test — can we create a Newsletter at all?
        We check the title and description are stored correctly.
        """
        newsletter = Newsletter.objects.create(
            title="Weekly Digest",
            description="A weekly roundup of top stories.",
            author=self.journalist,
        )
        self.assertEqual(newsletter.title, "Weekly Digest")
        self.assertEqual(
            newsletter.description,
            "A weekly roundup of top stories.",
        )

    def test_default_status_is_draft(self):
        """
        When no status is provided, the newsletter should default
        to 'draft', matching the same workflow as Article.
        A journalist always starts writing before submitting.
        """
        newsletter = Newsletter.objects.create(
            title="Draft Newsletter",
            description="Not ready yet.",
            author=self.journalist,
        )
        self.assertEqual(newsletter.status, "draft")

    def test_newsletter_str_returns_title(self):
        """
        __str__() should return the newsletter title.
        """
        newsletter = Newsletter.objects.create(
            title="Morning Briefing",
            description="Start your day informed.",
            author=self.journalist,
        )
        self.assertEqual(str(newsletter), "Morning Briefing")

    def test_newsletter_has_correct_author(self):
        """
        The newsletter's author FK should point to the journalist
        we assigned. We compare primary keys to avoid any
        potential object identity issues.
        """
        newsletter = Newsletter.objects.create(
            title="Author Test Newsletter",
            description="Testing author assignment.",
            author=self.journalist,
        )
        self.assertEqual(
            newsletter.author.pk, self.journalist.pk
        )


class NewsletterStatusWorkflowTest(TestCase):
    """
    Tests for the draft → pending → published status workflow.
    Newsletter follows the exact same workflow as Article —
    it must be submitted for review before an editor can publish it.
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
        self.newsletter = Newsletter.objects.create(
            title="Workflow Newsletter",
            description="Testing the workflow.",
            author=self.journalist,
        )

    def test_submit_for_review_changes_status_to_pending(self):
        """
        submit_for_review() should move the newsletter from
        'draft' to 'pending'. We use refresh_from_db() to confirm
        the change was saved to the database, not just in memory.
        """
        self.newsletter.submit_for_review()
        self.newsletter.refresh_from_db()
        self.assertEqual(self.newsletter.status, "pending")

    def test_publish_changes_status_to_published(self):
        """
        publish() should move the newsletter from 'pending'
        to 'published'. We first submit for review to get it
        into the correct state before calling publish().
        """
        self.newsletter.submit_for_review()
        self.newsletter.publish()
        self.newsletter.refresh_from_db()
        self.assertEqual(self.newsletter.status, "published")

    def test_draft_cannot_be_published_directly(self):
        """
        A newsletter in 'draft' status cannot be published directly.
        publish() should raise a ValueError if called on a draft,
        enforcing the same workflow rule as Article.
        """
        with self.assertRaises(ValueError):
            self.newsletter.publish()

    def test_submit_for_review_fails_if_already_pending(self):
        """
        Calling submit_for_review() on an already pending newsletter
        should raise a ValueError. You cannot submit the same
        newsletter for review twice.
        """
        self.newsletter.submit_for_review()
        with self.assertRaises(ValueError):
            self.newsletter.submit_for_review()


class NewsletterArticleRelationshipTest(TestCase):
    """Tests for the Newsletter M2M relationship with Article."""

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
            name="Uncategorised",
            defaults={"description": "Default category"},
        )
        self.newsletter = Newsletter.objects.create(
            title="Article Relationship Newsletter",
            description="Testing article relationships.",
            author=self.journalist,
        )
        self.article1 = Article.objects.create(
            title="First Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )
        self.article2 = Article.objects.create(
            title="Second Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )

    def test_article_can_be_added_to_newsletter(self):
        """
        add_article() should add an article to the newsletter's
        M2M articles field. We confirm with .exists().
        """
        self.newsletter.add_article(self.article1)
        self.assertIn(self.article1, self.newsletter.articles.all())

    def test_article_can_be_removed_from_newsletter(self):
        """
        remove_article() should remove an article from the
        newsletter. After removing, the article should no longer
        appear in the newsletter's articles queryset.
        """
        self.newsletter.add_article(self.article1)
        self.newsletter.remove_article(self.article1)
        self.assertNotIn(
            self.article1, self.newsletter.articles.all()
        )

    def test_newsletter_can_have_multiple_articles(self):
        """
        A newsletter can contain many articles.
        We add two articles and confirm the count is 2.
        """
        self.newsletter.add_article(self.article1)
        self.newsletter.add_article(self.article2)
        self.assertEqual(self.newsletter.articles.count(), 2)
