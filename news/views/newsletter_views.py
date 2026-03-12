from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from news.models import Newsletter, ApprovalLog
from news.forms import NewsletterForm
from news.views.article_views import (
    _footer_context,
    _require_journalist_or_editor,
    _require_editor,
)

User = get_user_model()


def newsletter_list(request):
    """
    GET /newsletters/

    Paginated list of published newsletters with optional
    ?author=<pk> filter.
    """
    published = Newsletter.objects.filter(
        status="published",
    ).select_related(
        "author", "publisher",
    ).prefetch_related("articles").order_by("-published_at")

    author_id = request.GET.get("author")
    active_author = None

    if author_id:
        try:
            active_author = User.objects.get(pk=author_id)
            published = published.filter(author=active_author)
        except User.DoesNotExist:
            pass

    paginator = Paginator(published, 8)
    newsletters = paginator.get_page(request.GET.get("page"))

    authors = User.objects.filter(
        newsletters__status="published",
    ).distinct()

    context = {
        "newsletters": newsletters,
        "authors": authors,
        "active_author": active_author,
        "top_authors": authors[:5],
        **_footer_context(),
    }
    return render(request, "news/newsletters.html", context)


def newsletter_detail(request, pk):
    """
    GET /newsletters/<pk>/

    Shows a single newsletter issue with all its articles.
    Unpublished newsletters are only visible to their author
    or an editor.

    comments — all comments on this newsletter, oldest first.
    is_subscribed — whether the current user is subscribed.
    """
    from news.models import Comment

    newsletter = get_object_or_404(
        Newsletter.objects.select_related(
            "author", "publisher",
        ).prefetch_related(
            "articles__author",
            "articles__category",
        ),
        pk=pk,
    )

    if newsletter.status != "published":
        if not request.user.is_authenticated:
            return redirect("login")
        if (
            request.user != newsletter.author
            and request.user.role != "EDITOR"
        ):
            messages.error(
                request, "This newsletter is not available.",
            )
            return redirect("home")

    other_newsletters = Newsletter.objects.filter(
        status="published",
        author=newsletter.author,
    ).exclude(pk=pk).order_by("-published_at")[:3]

    is_subscribed = (
        request.user.is_authenticated
        and request.user.subscribed_newsletters.filter(
            pk=pk,
        ).exists()
    )

    comments = Comment.objects.filter(
        newsletter=newsletter,
    ).select_related("user").order_by("created_at")

    context = {
        "newsletter": newsletter,
        "other_newsletters": other_newsletters,
        "subscribed": is_subscribed,
        "comments": comments,
        **_footer_context(),
    }
    return render(
        request, "news/newsletter_detail.html", context,
    )


@login_required
def newsletter_create(request):
    """
    GET  /newsletters/create/  — render blank form
    POST /newsletters/create/  — save new draft
    """
    denied = _require_journalist_or_editor(request)
    if denied:
        return denied

    if request.method == "POST":
        form = NewsletterForm(request.POST, user=request.user)
        if form.is_valid():
            newsletter = form.save(commit=False)
            newsletter.author = request.user
            newsletter.status = "draft"
            newsletter.save()
            form.save_m2m()
            messages.success(
                request,
                f'Newsletter "{newsletter.title}" saved as draft.',
            )
            return redirect(
                "newsletter_detail", pk=newsletter.pk,
            )
    else:
        form = NewsletterForm(user=request.user)

    context = {
        "form": form,
        "action": "Create",
        **_footer_context(),
    }
    return render(
        request, "news/newsletter_form.html", context,
    )


@login_required
def newsletter_edit(request, pk):
    """
    GET  /newsletters/<pk>/edit/  — render pre-filled form
    POST /newsletters/<pk>/edit/  — save changes

    Only the author or an editor may edit a newsletter.
    """
    newsletter = get_object_or_404(Newsletter, pk=pk)

    if (
        request.user != newsletter.author
        and request.user.role != "EDITOR"
    ):
        messages.error(
            request,
            "You do not have permission to edit this newsletter.",
        )
        return redirect("newsletter_detail", pk=pk)

    if request.method == "POST":
        form = NewsletterForm(
            request.POST,
            instance=newsletter,
            user=request.user,
        )
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Newsletter "{newsletter.title}" updated.',
            )
            return redirect(
                "newsletter_detail", pk=newsletter.pk,
            )
    else:
        form = NewsletterForm(
            instance=newsletter, user=request.user,
        )

    context = {
        "form": form,
        "newsletter": newsletter,
        "action": "Edit",
        **_footer_context(),
    }
    return render(
        request, "news/newsletter_form.html", context,
    )


@login_required
def newsletter_submit(request, pk):
    """
    POST /newsletters/<pk>/submit/

    Calls newsletter.submit_for_review(). The model method
    raises ValueError if the newsletter is not a draft.
    """
    newsletter = get_object_or_404(Newsletter, pk=pk)

    if request.user != newsletter.author:
        messages.error(
            request,
            "You can only submit your own newsletters.",
        )
        return redirect("newsletter_detail", pk=pk)

    if request.method == "POST":
        try:
            newsletter.submit_for_review()
            messages.success(
                request,
                f'"{newsletter.title}" submitted for review.',
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("newsletter_detail", pk=pk)


@login_required
def newsletter_approve(request, pk):
    """
    POST /newsletters/<pk>/approve/

    Calls newsletter.publish() and creates an ApprovalLog.
    Only editors may approve.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    newsletter = get_object_or_404(Newsletter, pk=pk)

    if request.method == "POST":
        try:
            newsletter.publish()
            ApprovalLog.log_approval(
                content_type="newsletter",
                obj=newsletter,
                approved_by=request.user,
            )
            messages.success(
                request,
                f'"{newsletter.title}" approved and published.',
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("newsletter_detail", pk=pk)


@login_required
def newsletter_reject(request, pk):
    """
    POST /newsletters/<pk>/reject/

    Sends the newsletter back to Draft and stores the editor's
    note explaining what changes are needed. Only editors may
    reject newsletters.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    newsletter = get_object_or_404(Newsletter, pk=pk)

    if request.method == "POST":
        note = request.POST.get("rejection_note", "").strip()
        try:
            newsletter.reject(note=note)
            messages.warning(
                request,
                f'"{newsletter.title}" returned to the journalist '
                "for changes.",
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("newsletter_detail", pk=pk)
