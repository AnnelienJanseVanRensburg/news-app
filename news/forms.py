"""
news.forms
==========

Django form classes for the Daily News application.

This module contains all forms used across the site, covering
user registration, article and newsletter creation, profile
editing, publisher management, and the admin user creation form.

Each form that accepts a ``user`` keyword argument uses it to
scope querysets and apply role-appropriate field configurations
at instantiation time rather than in the view.
"""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from news.models import Article, Newsletter, Category, Tag, Publisher

User = get_user_model()


class RegisterForm(UserCreationForm):
    """
    Public registration form for new user accounts.

    Extends Django's built-in ``UserCreationForm``, which already
    handles password validation and the password1/password2 match
    check. Adds ``first_name``, ``last_name``, ``email``, and
    ``role`` fields on top.

    Role choices include ``READER``, ``JOURNALIST``, and
    ``EDITOR`` — all three roles can self-register via the public
    registration page.

    :param first_name: The user's first name (optional)
    :type first_name: str, optional
    :param last_name: The user's last name (optional)
    :type last_name: str, optional
    :param email: A unique email address used for password resets
        and email notifications
    :type email: str
    :param role: The role the user is registering as. One of
        ``READER``, ``JOURNALIST``, or ``EDITOR``
    :type role: str
    """

    ROLE_CHOICES = [
        ("READER", "Reader"),
        ("JOURNALIST", "Journalist"),
        ("EDITOR", "Editor"),
    ]

    first_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "First name",
            }
        ),
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Last name",
            }
        ),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "placeholder": "your@email.com",
            }
        ),
    )
    role = forms.ChoiceField(
        choices=ROLE_CHOICES,
        initial="READER",
        widget=forms.RadioSelect,
    )

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "username",
            "email",
            "role",
            "password1",
            "password2",
        ]
        widgets = {
            "username": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Choose a username",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply form-control class to the password fields
        # which are defined by UserCreationForm, not here
        self.fields["password1"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Choose a password",
            }
        )
        self.fields["password2"].widget.attrs.update(
            {
                "class": "form-control",
                "placeholder": "Repeat your password",
            }
        )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        user.role = self.cleaned_data["role"]
        if commit:
            user.save()
        return user


class ArticleForm(forms.ModelForm):
    """
    Form for creating and editing articles.

    The tags field uses a ModelMultipleChoiceField with
    CheckboxSelectMultiple so journalists can tick multiple
    tags without a Ctrl+click multiselect box.

    Fields excluded:
    - author       set in the view from request.user
    - status       controlled via submit/approve actions
    - published_at set automatically when approved
    - created_at / updated_at auto fields
    """

    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = Article
        fields = [
            "title",
            "excerpt",
            "content",
            "category",
            "publisher",
            "tags",
            "featured_image",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Article headline",
                }
            ),
            "excerpt": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "A short summary shown in listings",
                }
            ),
            "content": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 18,
                    "placeholder": "Write your article here...",
                }
            ),
            "category": forms.Select(
                attrs={"class": "form-select"}
            ),
            "publisher": forms.Select(
                attrs={"class": "form-select"}
            ),
            "featured_image": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["publisher"].required = False
        self.fields["publisher"].empty_label = "— No publisher —"
        self.fields["category"].empty_label = None
        self._user = user

    def clean_publisher(self):
        """
        Returns the selected publisher as-is. All publishers
        are available to all users — no membership restriction.
        """
        return self.cleaned_data.get("publisher")


class NewsletterForm(forms.ModelForm):
    """
    Form for creating and editing newsletters.

    The articles field lets a journalist pick which of their
    published articles to include in this newsletter issue.
    It is filtered in the view to only show the journalist's
    own published articles.
    """

    articles = forms.ModelMultipleChoiceField(
        queryset=Article.objects.none(),
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    class Meta:
        model = Newsletter
        fields = [
            "title",
            "description",
            "publisher",
            "articles",
        ]
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Newsletter issue title",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": (
                        "A short summary of what this "
                        "newsletter edition covers."
                    ),
                }
            ),
            "publisher": forms.Select(
                attrs={"class": "form-select"}
            ),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["publisher"].required = False
        self.fields["publisher"].empty_label = "— No publisher —"
        if user is not None:
            # Determine the publisher from a bound instance or
            # submitted POST data so we can widen the article
            # queryset for editors working on a publisher newsletter.
            instance = kwargs.get("instance")
            publisher = None
            if instance and instance.publisher_id:
                publisher = instance.publisher

            is_editor = user.role == "EDITOR"

            if is_editor and publisher is not None:
                # Editors can include published articles from any
                # journalist who belongs to the same publisher.
                self.fields["articles"].queryset = (
                    Article.objects.filter(
                        status="published",
                        author__in=publisher.journalists.all(),
                    ) | Article.objects.filter(
                        status="published",
                        author=user,
                    )
                ).distinct()
            else:
                # Journalists (and editors on independent newsletters)
                # can only include their own published articles.
                self.fields["articles"].queryset = (
                    Article.objects.filter(
                        author=user,
                        status="published",
                    )
                )

            # All publishers are visible to all users — the
            # approval workflow handles access control.
            self._user = user

    def clean_publisher(self):
        """
        Returns the selected publisher as-is. All publishers
        are available to all users — no membership restriction.
        """
        return self.cleaned_data.get("publisher")


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "description"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }


class TagForm(forms.ModelForm):
    class Meta:
        model = Tag
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
        }


class PublisherForm(forms.ModelForm):
    """
    Form for creating and editing publishers.

    Used by superusers in the admin dashboard. The logo field
    is optional — publishers can be created without one.
    """

    class Meta:
        model = Publisher
        fields = [
            "name",
            "description",
            "logo",
            "website",
        ]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Publisher name",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Short description",
                }
            ),
            "logo": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
            "website": forms.URLInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "https://example.com",
                }
            ),
        }


class EditProfileForm(forms.ModelForm):
    """
    Form for editing a user's own profile details.

    Covers the fields a user can change themselves:
    first name, last name, email, bio, and avatar.
    Username and role are intentionally excluded — username
    changes break URLs and role changes are admin-only.

    Password changes are handled separately by Django's built-in
    PasswordChangeView so we don't need to handle hashing here.
    """

    class Meta:
        model = get_user_model()
        fields = [
            "first_name",
            "last_name",
            "email",
            "bio",
            "avatar",
        ]
        widgets = {
            "first_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "First name",
                }
            ),
            "last_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Last name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "your@email.com",
                }
            ),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": (
                        "Tell readers a little about yourself..."
                    ),
                }
            ),
            "avatar": forms.ClearableFileInput(
                attrs={"class": "form-control"}
            ),
        }

    def clean_email(self):
        """
        Ensures the new email address is not already taken by
        another user account.
        """
        email = self.cleaned_data.get("email")
        User = get_user_model()
        qs = User.objects.filter(email=email).exclude(
            pk=self.instance.pk,
        )
        if qs.exists():
            raise forms.ValidationError(
                "This email address is already in use."
            )
        return email


class AdminCreateUserForm(UserCreationForm):
    """
    Form for superusers to create new user accounts directly
    from the admin dashboard.

    Extends UserCreationForm to include role selection so the
    superuser can create Readers, Journalists, or Editors
    without going through the Django admin panel.

    Email is included but optional — consistent with the rest
    of the app where email is used for password reset.
    """

    role = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        User = get_user_model()
        self.fields["role"].choices = User.Role.choices
        self.fields["username"].widget.attrs[
            "class"
        ] = "form-control"
        self.fields["email"].widget.attrs[
            "class"
        ] = "form-control"
        self.fields["password1"].widget.attrs[
            "class"
        ] = "form-control"
        self.fields["password2"].widget.attrs[
            "class"
        ] = "form-control"

    class Meta:
        model = get_user_model()
        fields = [
            "username",
            "email",
            "role",
            "password1",
            "password2",
        ]
