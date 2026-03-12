from django.test import TestCase
from django.contrib.auth.models import Group
from django.utils import timezone
from news.models import (
    ApprovalLog,
    CustomUser,
    Article,
    Newsletter,
    Category,
)


class ApprovalLogSetUpMixin:
    """
    A mixin that provides common setUp logic for all ApprovalLog
    test classes. Instead of repeating the same setUp code in
    every class, we inherit from this mixin and get the shared
    objects for free.

    A mixin is not a TestCase itself — it just provides methods
    that other TestCase classes can inherit alongside TestCase.
    """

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
            title="Test Article",
            excerpt="Summary.",
            content="Content.",
            author=self.journalist,
            category=self.category,
        )
        self.newsletter = Newsletter.objects.create(
            title="Test Newsletter",
            description="A test newsletter.",
            author=self.journalist,
        )


class ApprovalLogCreationTest(ApprovalLogSetUpMixin, TestCase):
    """Tests for creating ApprovalLog objects and checking fields."""

    def test_approval_log_created_for_article(self):
        """
        Basic smoke test — can we create an ApprovalLog for
        an article approval? We check the content_type and
        the approved_by fields are stored correctly.
        """
        log = ApprovalLog.objects.create(
            content_type="article",
            article=self.article,
            approved_by=self.editor,
        )
        self.assertEqual(log.content_type, "article")
        self.assertEqual(log.approved_by.pk, self.editor.pk)

    def test_approval_log_created_for_newsletter(self):
        """
        Same smoke test but for a newsletter approval.
        """
        log = ApprovalLog.objects.create(
            content_type="newsletter",
            newsletter=self.newsletter,
            approved_by=self.editor,
        )
        self.assertEqual(log.content_type, "newsletter")
        self.assertEqual(log.approved_by.pk, self.editor.pk)

    def test_approved_at_is_set_automatically(self):
        """
        approved_at should be set automatically when the log entry
        is created, using auto_now_add=True on the DateTimeField.
        We confirm it is not None and that it is a recent timestamp
        by checking it falls within the last few seconds.
        """
        before = timezone.now()
        log = ApprovalLog.objects.create(
            content_type="article",
            article=self.article,
            approved_by=self.editor,
        )
        after = timezone.now()
        self.assertIsNotNone(log.approved_at)
        self.assertGreaterEqual(log.approved_at, before)
        self.assertLessEqual(log.approved_at, after)

    def test_notified_defaults_to_false(self):
        """
        When a log entry is first created, notified should be False.
        It is only set to True after the email notifications have
        been successfully sent to subscribers.
        """
        log = ApprovalLog.objects.create(
            content_type="article",
            article=self.article,
            approved_by=self.editor,
        )
        self.assertFalse(log.notified)


class ApprovalLogContentTypeTest(ApprovalLogSetUpMixin, TestCase):
    """
    Tests for the content_type logic — exactly one of article
    or newsletter should be set, and the other should be None.
    This enforces the rule that a log entry refers to one thing
    at a time, never both.
    """

    def test_article_log_has_null_newsletter(self):
        """
        When an article is approved, the newsletter FK on the
        log entry should be None — we are logging an article
        approval, not a newsletter approval.
        """
        log = ApprovalLog.objects.create(
            content_type="article",
            article=self.article,
            approved_by=self.editor,
        )
        self.assertIsNone(log.newsletter)

    def test_newsletter_log_has_null_article(self):
        """
        When a newsletter is approved, the article FK on the
        log entry should be None — we are logging a newsletter
        approval, not an article approval.
        """
        log = ApprovalLog.objects.create(
            content_type="newsletter",
            newsletter=self.newsletter,
            approved_by=self.editor,
        )
        self.assertIsNone(log.article)

    def test_content_type_is_article_for_article_log(self):
        """
        The content_type CharField should explicitly be set to
        'article' when logging an article approval.
        """
        log = ApprovalLog.objects.create(
            content_type="article",
            article=self.article,
            approved_by=self.editor,
        )
        self.assertEqual(log.content_type, "article")

    def test_content_type_is_newsletter_for_newsletter_log(self):
        """
        The content_type CharField should explicitly be set to
        'newsletter' when logging a newsletter approval.
        """
        log = ApprovalLog.objects.create(
            content_type="newsletter",
            newsletter=self.newsletter,
            approved_by=self.editor,
        )
        self.assertEqual(log.content_type, "newsletter")


class ApprovalLogMethodTest(ApprovalLogSetUpMixin, TestCase):
    """Tests for the log_approval() method on ApprovalLog."""

    def test_log_approval_creates_log_entry_for_article(self):
        """
        log_approval() is a class method that creates a new
        ApprovalLog entry. After calling it, we confirm exactly
        one log entry exists and that it references the correct
        article and editor.
        """
        ApprovalLog.log_approval(
            content_type="article",
            obj=self.article,
            approved_by=self.editor,
        )
        self.assertEqual(ApprovalLog.objects.count(), 1)
        log = ApprovalLog.objects.first()
        self.assertEqual(log.article.pk, self.article.pk)
        self.assertEqual(log.approved_by.pk, self.editor.pk)

    def test_log_approval_creates_log_entry_for_newsletter(self):
        """
        Same test but for a newsletter approval.
        After calling log_approval(), one entry should exist
        referencing the correct newsletter and editor.
        """
        ApprovalLog.log_approval(
            content_type="newsletter",
            obj=self.newsletter,
            approved_by=self.editor,
        )
        self.assertEqual(ApprovalLog.objects.count(), 1)
        log = ApprovalLog.objects.first()
        self.assertEqual(log.newsletter.pk, self.newsletter.pk)
        self.assertEqual(log.approved_by.pk, self.editor.pk)
