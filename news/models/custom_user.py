from django.contrib.auth.models import AbstractUser, Group
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class CustomUser(AbstractUser):
    """
    Custom user model that extends Django's built-in AbstractUser.

    We extend AbstractUser rather than AbstractBaseUser because
    AbstractUser gives us username, email, password, is_staff,
    is_active, date_joined and all authentication logic for free.
    We only need to add our role field and M2M subscriptions on top.

    AbstractUser already defines username and password. We redefine
    email here to add the unique constraint Django does not enforce
    by default.
    """

    class Role(models.TextChoices):
        """
        TextChoices creates a set of valid string choices for the
        role field. Defining them here as a nested class keeps them
        tied to the model and avoids magic strings scattered across
        the codebase.

        Usage:  CustomUser.Role.READER  →  "READER"
                user.get_role_display() →  "Reader"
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

    # M2M to self — a reader can follow many journalists.
    # symmetrical=False means following is one-directional:
    # if Alice follows Bob, Bob does not automatically follow Alice.
    # related_name="followers" lets us do journalist.followers.all()
    # to get everyone subscribed to that journalist.
    subscribed_journalists = models.ManyToManyField(
        "self",
        symmetrical=False,
        blank=True,
        related_name="followers",
        help_text="Journalists this user is subscribed to.",
    )

    # M2M to Publisher — defined with a string reference because
    # Publisher is declared in a separate file. Django resolves
    # string references like "Publisher" within the same app.
    subscribed_publishers = models.ManyToManyField(
        "Publisher",
        blank=True,
        related_name="subscribers",
        help_text="Publishers this user is subscribed to.",
    )

    # M2M to Newsletter — same string reference pattern.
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
        return self.username

    def get_role(self):
        """
        Returns the human-readable label for the user's role.

        Django generates get_<field>_display() automatically for
        any field with choices, but we define get_role() explicitly
        so it is clear and self-documenting in the codebase.

        Example:
            user.role         →  "JOURNALIST"
            user.get_role()   →  "Journalist"
        """
        return self.get_role_display()

    def assign_to_group(self):
        """
        Adds this user to the Django Group that matches their role.

        Django Groups control permissions. By assigning users to a
        group on creation, we can grant permissions to the whole
        group rather than to individual users.

        This method is called automatically by the post_save signal
        below — it should not need to be called manually.
        """
        group, _ = Group.objects.get_or_create(
            name=self.get_role()
        )
        self.groups.add(group)


@receiver(post_save, sender=CustomUser)
def assign_group_on_create(sender, instance, created, **kwargs):
    """
    Signal receiver that calls assign_to_group() whenever a new
    CustomUser is saved for the first time (created=True).

    post_save fires after every save(). The 'created' flag is True
    only on INSERT (new record), False on UPDATE (existing record).
    We only assign the group once — on creation.

    This lives outside the class because Django signals are
    module-level functions, not methods.
    """
    if created:
        instance.assign_to_group()
