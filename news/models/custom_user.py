"""
news.models.custom_user
=======================

Defines the ``CustomUser`` model, which extends Django's built-in
``AbstractUser`` with a role field, profile fields, and M2M
subscription relationships.

The ``post_save`` signal at the bottom of this module automatically
assigns each new user to the Django Group that matches their role,
enabling group-based permission management.
"""

from django.contrib.auth.models import AbstractUser, Group
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class CustomUser(AbstractUser):
    """
    Custom user model that extends Django's built-in
    ``AbstractUser``.

    Adds a ``role`` field (Reader, Journalist, or Editor),
    profile fields (``bio``, ``avatar``), and M2M subscription
    relationships to journalists, publishers, and newsletters.

    ``AbstractUser`` is used rather than ``AbstractBaseUser``
    because it provides username, email, password, authentication
    logic, and admin integration out of the box. Only the role
    field and subscription relationships need to be added on top.

    :param bio: A short personal bio shown on the user's profile page
    :type bio: str, optional
    :param avatar: An optional profile picture uploaded to
        ``media/avatars/``
    :type avatar: ImageField, optional
    :param role: The user's role in the system — controls which
        views and actions are accessible. Defaults to ``READER``
    :type role: str
    :param subscribed_journalists: Journalists this user follows
    :type subscribed_journalists: ManyToManyField to self
    :param subscribed_publishers: Publishers this user follows
    :type subscribed_publishers: ManyToManyField to Publisher
    :param subscribed_newsletters: Newsletters this user follows
    :type subscribed_newsletters: ManyToManyField to Newsletter
    """

    class Role(models.TextChoices):
        """
        Enumeration of valid user roles.

        Uses Django's ``TextChoices`` to create a set of validated
        string choices for the ``role`` field. Defining them as a
        nested class keeps them tied to the model and avoids magic
        strings scattered across the codebase.

        Usage::

            CustomUser.Role.READER      # → "READER"
            user.get_role_display()     # → "Reader"
        """

        READER = "READER", "Reader"
        JOURNALIST = "JOURNALIST", "Journalist"
        EDITOR = "EDITOR", "Editor"

    email = models.EmailField(
        unique=True,
        help_text="Required. Must be unique across all users.",
    )

    bio = models.TextField(
        blank=True,
        default="",
        db_default="",
        help_text="A short personal bio shown on the profile page.",
    )

    avatar = models.ImageField(
        upload_to="avatars/",
        blank=True,
        null=True,
        help_text="Optional profile picture.",
    )

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.READER,
        help_text="Determines what the user can do in the system.",
    )

    subscribed_journalists = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="followers",
        help_text="Journalists this user is subscribed to.",
    )

    subscribed_publishers = models.ManyToManyField(
        "Publisher",
        blank=True,
        related_name="subscribers",
        help_text="Publishers this user is subscribed to.",
    )

    subscribed_newsletters = models.ManyToManyField(
        "Newsletter",
        blank=True,
        related_name="subscribers",
        help_text="Newsletters this user is subscribed to.",
    )

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["username"]

    def __str__(self):
        """
        Return the username as the string representation.

        :returns: The user's username
        :rtype: str
        """
        return self.username

    def get_role(self):
        """
        Return the human-readable label for the user's role.

        Django generates ``get_<field>_display()`` automatically
        for any field with choices. This method wraps it explicitly
        so it is clear and self-documenting in the codebase.

        Example::

            user.role        # → "JOURNALIST"
            user.get_role()  # → "Journalist"

        :returns: The display label for the user's current role
        :rtype: str
        """
        return self.get_role_display()

    def assign_to_group(self):
        """
        Add this user to the Django ``Group`` that matches their
        role.

        Django Groups control permissions. By assigning users to a
        group on creation, permissions can be granted to the whole
        group rather than to individual users.

        This method is called automatically by the ``post_save``
        signal below and should not need to be called manually.

        :returns: None
        :rtype: None
        """
        group, _ = Group.objects.get_or_create(
            name=self.get_role()
        )
        self.groups.add(group)


@receiver(post_save, sender=CustomUser)
def assign_group_on_create(sender, instance, created, **kwargs):
    """
    Signal receiver that assigns a new ``CustomUser`` to the
    appropriate Django ``Group`` immediately after creation.

    ``post_save`` fires after every ``save()`` call. The ``created``
    flag is ``True`` only on ``INSERT`` (new record) and ``False``
    on ``UPDATE`` (existing record), so group assignment only
    happens once — when the user is first created.

    :param sender: The model class that triggered the signal
        (always ``CustomUser``)
    :type sender: type
    :param instance: The ``CustomUser`` instance that was saved
    :type instance: CustomUser
    :param created: ``True`` if a new record was created,
        ``False`` if an existing record was updated
    :type created: bool
    :param kwargs: Additional keyword arguments passed by the
        signal dispatcher
    :returns: None
    :rtype: None
    """
    if created:
        instance.assign_to_group()
