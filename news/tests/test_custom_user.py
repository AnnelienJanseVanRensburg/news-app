from django.test import TestCase
from django.contrib.auth.models import Group
from django.db import IntegrityError
from news.models import CustomUser, Publisher


class CustomUserCreationTest(TestCase):
    """Tests for creating CustomUser objects."""

    def setUp(self):
        """
        setUp runs before EVERY test method in this class.
        We create the three Groups here because in the real app
        they are auto-created by a signal or data migration.
        Without them, the group-assignment tests would fail.
        """
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

    def test_create_user_successfully(self):
        """
        The most basic test — can we create a user at all?
        create_user() is Django's built-in method that hashes
        the password automatically before saving.
        """
        user = CustomUser.objects.create_user(
            username="john",
            email="john@example.com",
            password="securepassword123",
        )
        self.assertEqual(user.username, "john")
        self.assertEqual(user.email, "john@example.com")

    def test_default_role_is_reader(self):
        """
        When no role is provided, the user should default to READER.
        This maps to our CharField(choices=..., default="READER") on
        the model.
        """
        user = CustomUser.objects.create_user(
            username="jane",
            email="jane@example.com",
            password="securepassword123",
        )
        self.assertEqual(user.role, "READER")

    def test_password_is_hashed(self):
        """
        Passwords must NEVER be stored as plain text.
        Django's create_user() hashes the password automatically.
        We check that the stored value is NOT the plain text password,
        and that check_password() confirms it is correct.
        """
        user = CustomUser.objects.create_user(
            username="hashtest",
            email="hash@example.com",
            password="mysecretpassword",
        )
        self.assertNotEqual(user.password, "mysecretpassword")
        self.assertTrue(user.check_password("mysecretpassword"))

    def test_username_must_be_unique(self):
        """
        Two users cannot share the same username.
        We expect an IntegrityError to be raised on the second create.
        assertRaises() acts as a context manager — it passes the test
        only if the error IS raised inside the 'with' block.
        """
        CustomUser.objects.create_user(
            username="duplicate",
            email="first@example.com",
            password="password123",
        )
        with self.assertRaises(IntegrityError):
            CustomUser.objects.create_user(
                username="duplicate",
                email="second@example.com",
                password="password123",
            )

    def test_email_must_be_unique(self):
        """
        Two users cannot share the same email address.
        Same pattern as the username uniqueness test above.
        """
        CustomUser.objects.create_user(
            username="user1",
            email="shared@example.com",
            password="password123",
        )
        with self.assertRaises(IntegrityError):
            CustomUser.objects.create_user(
                username="user2",
                email="shared@example.com",
                password="password123",
            )


class CustomUserRoleTest(TestCase):
    """Tests for the role field and get_role() method."""

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

    def test_get_role_returns_reader(self):
        """
        get_role() should return the human-readable role label.
        We test all three roles to make sure none are mislabelled.
        """
        user = CustomUser.objects.create_user(
            username="reader1",
            email="reader@example.com",
            password="password123",
            role="READER",
        )
        self.assertEqual(user.get_role(), "Reader")

    def test_get_role_returns_journalist(self):
        user = CustomUser.objects.create_user(
            username="journalist1",
            email="journalist@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.assertEqual(user.get_role(), "Journalist")

    def test_get_role_returns_editor(self):
        user = CustomUser.objects.create_user(
            username="editor1",
            email="editor@example.com",
            password="password123",
            role="EDITOR",
        )
        self.assertEqual(user.get_role(), "Editor")


class CustomUserGroupAssignmentTest(TestCase):
    """
    Tests for auto group assignment.
    When a user is created with a role, assign_to_group()
    should add them to the matching Django Group automatically.
    This is called in the post_save signal or overridden save().
    """

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

    def test_reader_is_assigned_to_reader_group(self):
        """
        After creating a READER, they should belong to the Reader group.
        user.groups.filter(...).exists() returns True if the user
        is in that group.
        """
        user = CustomUser.objects.create_user(
            username="reader2",
            email="reader2@example.com",
            password="password123",
            role="READER",
        )
        self.assertTrue(user.groups.filter(name="Reader").exists())

    def test_journalist_is_assigned_to_journalist_group(self):
        user = CustomUser.objects.create_user(
            username="journalist2",
            email="journalist2@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.assertTrue(user.groups.filter(name="Journalist").exists())

    def test_editor_is_assigned_to_editor_group(self):
        user = CustomUser.objects.create_user(
            username="editor2",
            email="editor2@example.com",
            password="password123",
            role="EDITOR",
        )
        self.assertTrue(user.groups.filter(name="Editor").exists())

    def test_user_is_not_in_wrong_group(self):
        """
        A journalist should NOT be in the Editor group.
        This catches a bug where someone accidentally assigns
        a user to all groups instead of just the right one.
        """
        user = CustomUser.objects.create_user(
            username="journalist3",
            email="journalist3@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.assertFalse(user.groups.filter(name="Editor").exists())


class CustomUserSubscriptionTest(TestCase):
    """
    Tests for the M2M subscription fields:
      - subscribed_journalists (M2M → CustomUser self-reference)
      - subscribed_publishers  (M2M → Publisher)
    """

    def setUp(self):
        Group.objects.get_or_create(name="Reader")
        Group.objects.get_or_create(name="Journalist")
        Group.objects.get_or_create(name="Editor")

        self.reader = CustomUser.objects.create_user(
            username="reader3",
            email="reader3@example.com",
            password="password123",
            role="READER",
        )
        self.journalist = CustomUser.objects.create_user(
            username="journalist4",
            email="journalist4@example.com",
            password="password123",
            role="JOURNALIST",
        )
        self.publisher = Publisher.objects.create(
            name="The Daily News",
            description="A test publisher",
        )

    def test_reader_can_subscribe_to_journalist(self):
        """
        Calling subscribed_journalists.add() should create
        the M2M relationship. We confirm by checking .exists().
        """
        self.reader.subscribed_journalists.add(self.journalist)
        self.assertTrue(
            self.reader.subscribed_journalists.filter(
                pk=self.journalist.pk
            ).exists()
        )

    def test_reader_can_unsubscribe_from_journalist(self):
        """
        After adding then removing, the journalist should no longer
        appear in subscribed_journalists.
        """
        self.reader.subscribed_journalists.add(self.journalist)
        self.reader.subscribed_journalists.remove(self.journalist)
        self.assertFalse(
            self.reader.subscribed_journalists.filter(
                pk=self.journalist.pk
            ).exists()
        )

    def test_reader_can_subscribe_to_publisher(self):
        """
        Same pattern but for the subscribed_publishers M2M field.
        """
        self.reader.subscribed_publishers.add(self.publisher)
        self.assertTrue(
            self.reader.subscribed_publishers.filter(
                pk=self.publisher.pk
            ).exists()
        )

    def test_subscription_count_is_correct(self):
        """
        If a reader subscribes to one journalist, the count should be 1.
        This guards against accidental duplicate entries.
        """
        self.reader.subscribed_journalists.add(self.journalist)
        self.assertEqual(
            self.reader.subscribed_journalists.count(), 1
        )
