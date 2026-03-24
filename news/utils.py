"""
news.utils
==========

Utility functions for the Daily News application.

Contains email notification helpers used by both the template
views (article_views, newsletter_views) and the API viewsets.
Keeping email logic here means the views stay thin and the
notification behaviour is easy to test in isolation.
"""

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse


def _build_absolute_url(path):
    """
    Build an absolute URL from a relative path.

    Uses ``SITE_URL`` from Django settings as the base, falling
    back to ``http://localhost:8000`` when the setting is not
    configured (e.g. during local development or tests).

    :param path: A relative URL path, e.g. ``/articles/1/``
    :type path: str
    :returns: The full absolute URL with no trailing slash on the base
    :rtype: str
    """
    base = getattr(settings, "SITE_URL", "http://localhost:8000")
    return base.rstrip("/") + path


def notify_approved(obj, content_type):
    """
    Send an approval email to the author of a published article
    or newsletter.

    The email is rendered from the template
    ``news/emails/notification_approved.txt`` and includes the
    content title and a direct link to the published item.

    The email is only sent when the author has a non-empty email
    address. Any SMTP failure is silenced so that a broken mail
    configuration never prevents the approval action from
    completing successfully.

    :param obj: A published ``Article`` or ``Newsletter`` instance
    :type obj: news.models.Article or news.models.Newsletter
    :param content_type: Human-readable content type label,
        either ``"article"`` or ``"newsletter"``
    :type content_type: str
    :returns: None
    :rtype: None
    """
    author = obj.author
    if not author.email:
        return

    if content_type == "article":
        detail_url = _build_absolute_url(
            reverse("article_detail", args=[obj.pk])
        )
    else:
        detail_url = _build_absolute_url(
            reverse("newsletter_detail", args=[obj.pk])
        )

    body = render_to_string(
        "news/emails/notification_approved.txt",
        {
            "author_name": (
                author.get_full_name() or author.username
            ),
            "content_type": content_type,
            "title": obj.title,
            "url": detail_url,
        },
    )

    try:
        send_mail(
            subject=f"Your {content_type} has been published",
            message=body,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[author.email],
            fail_silently=True,
        )
    except Exception:
        pass


def notify_rejected(obj, content_type, note=""):
    """
    Send a rejection email to the author of an article or
    newsletter that has been sent back for changes.

    The email is rendered from the template
    ``news/emails/notification_rejected.txt`` and includes the
    editor's feedback note alongside a link back to the content.

    The email is only sent when the author has a non-empty email
    address. Any SMTP failure is silenced so that a broken mail
    configuration never prevents the rejection action from
    completing successfully.

    :param obj: An ``Article`` or ``Newsletter`` instance that has
        been rejected and returned to draft status
    :type obj: news.models.Article or news.models.Newsletter
    :param content_type: Human-readable content type label,
        either ``"article"`` or ``"newsletter"``
    :type content_type: str
    :param note: The editor's feedback or rejection reason.
        Defaults to an empty string, displayed as
        ``"No note provided."`` in the email when empty
    :type note: str, optional
    :returns: None
    :rtype: None
    """
    author = obj.author
    if not author.email:
        return

    if content_type == "article":
        detail_url = _build_absolute_url(
            reverse("article_detail", args=[obj.pk])
        )
    else:
        detail_url = _build_absolute_url(
            reverse("newsletter_detail", args=[obj.pk])
        )

    body = render_to_string(
        "news/emails/notification_rejected.txt",
        {
            "author_name": (
                author.get_full_name() or author.username
            ),
            "content_type": content_type,
            "title": obj.title,
            "note": note or "No note provided.",
            "url": detail_url,
        },
    )

    try:
        send_mail(
            subject=f"Changes requested on your {content_type}",
            message=body,
            from_email=settings.EMAIL_HOST_USER,
            recipient_list=[author.email],
            fail_silently=True,
        )
    except Exception:
        pass
