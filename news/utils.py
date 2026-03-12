"""
Utility functions for the news app.

Currently contains email notification helpers used by both the
template views (article_views, newsletter_views) and the API
viewsets. Keeping email logic here means the views stay thin
and the notification behaviour is easy to test in isolation.
"""

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse


def _build_absolute_url(path):
    """
    Builds an absolute URL from a path using SITE_URL from
    settings, falling back to http://localhost:8000 for local
    development when SITE_URL is not configured.
    """
    base = getattr(settings, "SITE_URL", "http://localhost:8000")
    return base.rstrip("/") + path


def notify_approved(obj, content_type):
    """
    Sends an approval email to the journalist who authored
    the given article or newsletter.

    obj          — an Article or Newsletter instance (published)
    content_type — human-readable string: "article" or "newsletter"

    The email is sent only if the author has an email address.
    Failures are silenced so a broken SMTP config never prevents
    the approval action from completing.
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
    Sends a rejection email to the journalist who authored
    the given article or newsletter, including the editor's note.

    obj          — an Article or Newsletter instance (back to draft)
    content_type — human-readable string: "article" or "newsletter"
    note         — the editor's feedback string (may be empty)

    The email is sent only if the author has an email address.
    Failures are silenced so a broken SMTP config never prevents
    the rejection action from completing.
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
