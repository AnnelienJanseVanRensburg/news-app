from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from django.utils import timezone
from datetime import timedelta
from news.models import (
    Article,
    Category,
    Tag,
    Publisher,
    Newsletter,
    Bookmark,
    Like,
)
from news.forms import ArticleForm
from news.utils import notify_approved, notify_rejected


def _footer_context():
    """
    Returns context shared by every page that extends base.html.
    The footer needs a list of categories to build its links.
    """
    return {"footer_categories": Category.objects.all()}


def _require_journalist_or_editor(request):
    """
    Returns a redirect response if the user is not a journalist
    or editor, otherwise returns None.

    Used in views where @login_required is already applied so
    we know the user is authenticated — we just need to check
    their role.
    """
    if request.user.role not in ("JOURNALIST", "EDITOR"):
        messages.error(
            request,
            "You do not have permission to perform this action.",
        )
        return redirect("home")
    return None


def _require_editor(request):
    """Returns a redirect if the user is not an editor."""
    if request.user.role != "EDITOR":
        messages.error(
            request,
            "Only editors can perform this action.",
        )
        return redirect("home")
    return None


def home(request):
    """
    GET /

    Renders the homepage.

    featured_articles — the 4 most recently published articles
    used in the hero and sidebar top-stories layout.

    trending_articles — the top 3 articles by like count that
    were published in the last 24 hours.

    articles_by_category — dict of {category_name: queryset}
    for each category that has at least one published article.

    breaking_articles — the 5 most recent published articles
    for the ticker bar.
    """
    published = Article.objects.filter(
        status="published",
    ).select_related(
        "author", "category", "publisher",
    ).prefetch_related("tags").order_by("-published_at")

    featured_article = published.first()

    breaking_articles = published.exclude(
        pk=featured_article.pk if featured_article else None,
    )[:5]

    category_id = request.GET.get("category")
    active_category = None

    article_qs = published.exclude(
        pk=featured_article.pk if featured_article else None,
    )

    if category_id:
        try:
            active_category = Category.objects.get(pk=category_id)
            article_qs = article_qs.filter(category=active_category)
        except Category.DoesNotExist:
            pass

    paginator = Paginator(article_qs, 8)
    articles = paginator.get_page(request.GET.get("page"))

    since = timezone.now() - timedelta(hours=24)
    trending_articles = Article.objects.filter(
        status="published",
        published_at__gte=since,
    ).annotate(
        like_count=Count("likes"),
    ).order_by("-like_count", "-published_at")[:3]

    categories_qs = Category.objects.exclude(name="Uncategorised")
    articles_by_category = {}
    for cat in categories_qs:
        cat_articles = published.filter(category=cat)[:4]
        if cat_articles.exists():
            articles_by_category[cat.name] = cat_articles

    featured_articles = list(published[:4])

    context = {
        "featured_article": featured_article,
        "featured_articles": featured_articles,
        "breaking_articles": breaking_articles,
        "articles": articles,
        "articles_by_category": articles_by_category,
        "categories": Category.objects.all(),
        "active_category": active_category,
        "trending_articles": trending_articles,
        "newsletters": Newsletter.objects.filter(
            status="published",
        ).order_by("-published_at")[:4],
        "tags": Tag.objects.all(),
        "publishers": Publisher.objects.all(),
        **_footer_context(),
    }
    return render(request, "news/home.html", context)


def article_list(request):
    """
    GET /articles/

    Paginated list of published articles with optional filters:
      ?category=<id>  filter by category
      ?tag=<id>       filter by tag
    """
    published = Article.objects.filter(
        status="published",
    ).select_related(
        "author", "category", "publisher",
    ).prefetch_related("tags").order_by("-published_at")

    category_id = request.GET.get("category")
    tag_id = request.GET.get("tag")
    active_category = None
    active_tag = None

    if category_id:
        try:
            active_category = Category.objects.get(pk=category_id)
            published = published.filter(category=active_category)
        except Category.DoesNotExist:
            pass

    if tag_id:
        try:
            active_tag = Tag.objects.get(pk=tag_id)
            published = published.filter(tags=active_tag)
        except Tag.DoesNotExist:
            pass

    paginator = Paginator(published, 12)
    articles = paginator.get_page(request.GET.get("page"))

    context = {
        "articles": articles,
        "categories": Category.objects.all(),
        "tags": Tag.objects.all(),
        "active_category": active_category,
        "active_tag": active_tag,
        **_footer_context(),
    }
    return render(request, "news/article_list.html", context)


def article_detail(request, pk):
    """
    GET /articles/<pk>/

    Shows a single article. Unpublished articles are visible
    only to their author or an editor.

    related_articles — up to 4 published articles in the same
    category, excluding the current one.

    is_bookmarked / is_liked — booleans for the action buttons.

    like_count — derived from article.likes.count() so the
    displayed number is always accurate.

    comments — all comments on this article, oldest first.
    """
    article = get_object_or_404(
        Article.objects.select_related(
            "author", "category", "publisher",
        ).prefetch_related("tags"),
        pk=pk,
    )

    if article.status != "published":
        if not request.user.is_authenticated:
            return redirect("login")
        if (
            request.user != article.author
            and request.user.role != "EDITOR"
        ):
            messages.error(request, "This article is not available.")
            return redirect("home")

    related_articles = Article.objects.filter(
        status="published",
        category=article.category,
    ).exclude(pk=pk).order_by("-published_at")[:4]

    publisher_articles = []
    if article.publisher:
        publisher_articles = Article.objects.filter(
            status="published",
            publisher=article.publisher,
        ).exclude(pk=pk).order_by("-published_at")[:3]

    is_subscribed_to_author = (
        request.user.is_authenticated
        and request.user.subscribed_journalists.filter(
            pk=article.author.pk,
        ).exists()
    )

    is_bookmarked = (
        request.user.is_authenticated
        and Bookmark.objects.filter(
            user=request.user,
            article=article,
        ).exists()
    )

    is_liked = (
        request.user.is_authenticated
        and Like.objects.filter(
            user=request.user,
            article=article,
        ).exists()
    )

    like_count = article.likes.count()
    comments = article.comments.select_related("user").order_by(
        "created_at",
    )

    context = {
        "article": article,
        "related_articles": related_articles,
        "publisher_articles": publisher_articles,
        "is_subscribed_to_author": is_subscribed_to_author,
        "is_bookmarked": is_bookmarked,
        "is_liked": is_liked,
        "like_count": like_count,
        "comments": comments,
        **_footer_context(),
    }
    return render(request, "news/article_detail.html", context)


@login_required
def article_create(request):
    """
    GET  /articles/create/   — render blank form
    POST /articles/create/   — save new draft

    Only journalists and editors can create articles.
    The author is set automatically to request.user.
    On success the journalist is redirected to the new
    article's detail page.
    """
    denied = _require_journalist_or_editor(request)
    if denied:
        return denied

    if request.method == "POST":
        form = ArticleForm(
            request.POST, request.FILES, user=request.user,
        )
        if form.is_valid():
            article = form.save(commit=False)
            article.author = request.user
            article.status = "draft"
            article.save()
            form.save_m2m()
            messages.success(
                request,
                f'Article "{article.title}" saved as draft.',
            )
            return redirect("article_detail", pk=article.pk)
    else:
        form = ArticleForm(user=request.user)

    context = {
        "form": form,
        "action": "Create",
        **_footer_context(),
    }
    return render(request, "news/article_form.html", context)


@login_required
def article_edit(request, pk):
    """
    GET  /articles/<pk>/edit/  — render pre-filled form
    POST /articles/<pk>/edit/  — save changes

    Only the author or an editor may edit an article.
    Editing a published article is allowed for corrections.
    """
    article = get_object_or_404(Article, pk=pk)

    if (
        request.user != article.author
        and request.user.role != "EDITOR"
    ):
        messages.error(
            request,
            "You do not have permission to edit this article.",
        )
        return redirect("article_detail", pk=pk)

    if request.method == "POST":
        form = ArticleForm(
            request.POST,
            request.FILES,
            instance=article,
            user=request.user,
        )
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Article "{article.title}" updated.',
            )
            return redirect("article_detail", pk=article.pk)
    else:
        form = ArticleForm(instance=article, user=request.user)

    context = {
        "form": form,
        "article": article,
        "action": "Edit",
        **_footer_context(),
    }
    return render(request, "news/article_form.html", context)


@login_required
def article_delete(request, pk):
    """
    POST /articles/<pk>/delete/

    Deletes the article. Only the author (if draft) or an
    editor may delete. GET requests render a confirmation page.
    """
    article = get_object_or_404(Article, pk=pk)

    if (
        request.user != article.author
        and request.user.role != "EDITOR"
    ):
        messages.error(
            request,
            "You do not have permission to delete this article.",
        )
        return redirect("article_detail", pk=pk)

    if request.method == "POST":
        title = article.title
        article.delete()
        messages.success(request, f'Article "{title}" deleted.')
        return redirect("articles")

    context = {"article": article, **_footer_context()}
    return render(
        request, "news/article_confirm_delete.html", context,
    )


@login_required
def article_submit(request, pk):
    """
    POST /articles/<pk>/submit/

    Calls article.submit_for_review(). The model method raises
    a ValueError if the article is not currently a draft.
    """
    article = get_object_or_404(Article, pk=pk)

    if request.user != article.author:
        messages.error(
            request,
            "You can only submit your own articles.",
        )
        return redirect("article_detail", pk=pk)

    if request.method == "POST":
        try:
            article.submit_for_review()
            messages.success(
                request,
                f'"{article.title}" submitted for review.',
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("article_detail", pk=pk)


@login_required
def article_approve(request, pk):
    """
    POST /articles/<pk>/approve/

    Calls article.publish() and creates an ApprovalLog entry.
    Only editors may approve articles.
    """
    from news.models import ApprovalLog

    denied = _require_editor(request)
    if denied:
        return denied

    article = get_object_or_404(Article, pk=pk)

    if request.method == "POST":
        try:
            article.publish()
            ApprovalLog.log_approval(
                content_type="article",
                obj=article,
                approved_by=request.user,
            )
            notify_approved(article, "article")
            messages.success(
                request,
                f'"{article.title}" approved and published.',
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("article_detail", pk=pk)


@login_required
def article_reject(request, pk):
    """
    POST /articles/<pk>/reject/

    Sends the article back to Draft and stores the editor's
    note explaining what changes are needed. Only editors may
    reject articles. The journalist sees the note on their
    dashboard and on the article detail page.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    article = get_object_or_404(Article, pk=pk)

    if request.method == "POST":
        note = request.POST.get("rejection_note", "").strip()
        try:
            article.reject(note=note)
            notify_rejected(article, "article", note)
            messages.warning(
                request,
                f'"{article.title}" returned to the journalist '
                "for changes.",
            )
        except ValueError as e:
            messages.error(request, str(e))

    return redirect("article_detail", pk=pk)
