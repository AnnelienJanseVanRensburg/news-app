from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from news.models import (
    Article,
    Newsletter,
    Category,
    Tag,
    Bookmark,
    Like,
    Comment,
    Publisher,
)
from news.forms import (
    CategoryForm,
    TagForm,
    PublisherForm,
    EditProfileForm,
    AdminCreateUserForm,
)
from news.views.article_views import (
    _footer_context,
    _require_editor,
)

User = get_user_model()


@login_required
def subscribe_journalist(request, pk):
    """
    POST /journalists/<pk>/subscribe/

    Adds the journalist to request.user.subscribed_journalists.
    Silently ignores duplicate subscriptions because M2M add()
    is idempotent.
    """
    journalist = get_object_or_404(
        User, pk=pk, role="JOURNALIST",
    )
    if request.method == "POST":
        request.user.subscribed_journalists.add(journalist)
        name = journalist.get_full_name() or journalist.username
        messages.success(request, f"Subscribed to {name}.")
    return redirect(request.META.get("HTTP_REFERER") or "home")


@login_required
def unsubscribe_journalist(request, pk):
    """
    POST /journalists/<pk>/unsubscribe/

    Removes the journalist from request.user.subscribed_journalists.
    """
    journalist = get_object_or_404(
        User, pk=pk, role="JOURNALIST",
    )
    if request.method == "POST":
        request.user.subscribed_journalists.remove(journalist)
        name = journalist.get_full_name() or journalist.username
        messages.success(request, f"Unsubscribed from {name}.")
    return redirect(request.META.get("HTTP_REFERER") or "home")


@login_required
def subscribe_newsletter(request, pk):
    """
    POST /newsletters/<pk>/subscribe/

    Adds the newsletter to request.user.subscribed_newsletters.
    Only published newsletters can be subscribed to.
    """
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if newsletter.status != "published":
        messages.error(
            request,
            "You can only subscribe to published newsletters.",
        )
        return redirect(
            request.META.get("HTTP_REFERER") or "home"
        )
    if request.method == "POST":
        request.user.subscribed_newsletters.add(newsletter)
        messages.success(
            request, f'Subscribed to "{newsletter.title}".',
        )
    return redirect(request.META.get("HTTP_REFERER") or "home")


@login_required
def unsubscribe_newsletter(request, pk):
    """POST /newsletters/<pk>/unsubscribe/"""
    newsletter = get_object_or_404(Newsletter, pk=pk)
    if request.method == "POST":
        request.user.subscribed_newsletters.remove(newsletter)
        messages.success(
            request,
            f'Unsubscribed from "{newsletter.title}".',
        )
    return redirect(request.META.get("HTTP_REFERER") or "home")


@login_required
def toggle_bookmark(request, pk):
    """
    POST /articles/<pk>/bookmark/

    Creates a Bookmark if one does not exist, deletes it if
    it does. get_or_create() handles the toggle atomically so
    there is no race condition between check and create.
    """
    article = get_object_or_404(
        Article, pk=pk, status="published",
    )
    if request.method == "POST":
        bookmark, created = Bookmark.objects.get_or_create(
            user=request.user,
            article=article,
        )
        if not created:
            bookmark.delete()
            messages.success(request, "Bookmark removed.")
        else:
            messages.success(request, "Article bookmarked.")
    return redirect(
        request.META.get("HTTP_REFERER") or "article_detail",
        pk=pk,
    )


@login_required
def toggle_like(request, pk):
    """
    POST /articles/<pk>/like/

    Toggles a Like on an article for the logged-in user.
    """
    article = get_object_or_404(
        Article, pk=pk, status="published",
    )
    if request.method == "POST":
        like, created = Like.objects.get_or_create(
            user=request.user,
            article=article,
        )
        if not created:
            like.delete()
    return redirect(
        request.META.get("HTTP_REFERER") or "article_detail",
        pk=pk,
    )


@login_required
def add_comment(request, pk):
    """
    POST /articles/<pk>/comment/

    Adds a comment to a published article.
    """
    article = get_object_or_404(
        Article, pk=pk, status="published",
    )
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            Comment.objects.create(
                user=request.user,
                article=article,
                content=content,
            )
            messages.success(request, "Comment posted.")
        else:
            messages.error(request, "Comment cannot be empty.")
    return redirect("article_detail", pk=pk)


@login_required
def add_newsletter_comment(request, pk):
    """
    POST /newsletters/<pk>/comment/

    Adds a comment to a published newsletter.
    """
    newsletter = get_object_or_404(
        Newsletter, pk=pk, status="published",
    )
    if request.method == "POST":
        content = request.POST.get("content", "").strip()
        if content:
            Comment.objects.create(
                user=request.user,
                newsletter=newsletter,
                content=content,
            )
            messages.success(request, "Comment posted.")
        else:
            messages.error(request, "Comment cannot be empty.")
    return redirect("newsletter_detail", pk=pk)


@login_required
def my_bookmarks(request):
    """
    GET /bookmarks/

    Shows all articles the logged-in user has bookmarked,
    ordered most recently bookmarked first.
    """
    bookmarks = Bookmark.objects.filter(
        user=request.user,
    ).select_related(
        "article__category",
        "article__author",
    )

    context = {
        "bookmarks": bookmarks,
        **_footer_context(),
    }
    return render(request, "news/bookmarks.html", context)


@login_required
def edit_profile(request):
    """
    GET  /profile/edit/  — render pre-filled profile form
    POST /profile/edit/  — save changes and redirect to profile

    Any authenticated user can edit their own profile details.
    Username and role are not editable here.
    """
    if request.method == "POST":
        form = EditProfileForm(
            request.POST,
            request.FILES,
            instance=request.user,
        )
        if form.is_valid():
            form.save()
            messages.success(
                request, "Profile updated successfully.",
            )
            return redirect("reader_profile")
    else:
        form = EditProfileForm(instance=request.user)

    context = {
        "form": form,
        "action": "Edit Profile",
        **_footer_context(),
    }
    return render(request, "news/edit_profile.html", context)


@login_required
def reader_profile(request):
    """
    GET /profile/

    The logged-in user's personal profile page showing their
    activity: bookmarked articles, liked articles, subscribed
    journalists, and subscribed newsletters.

    Available to all authenticated users regardless of role.
    """
    user = request.user

    bookmarks = Bookmark.objects.filter(
        user=user,
    ).select_related(
        "article__category",
        "article__author",
    ).order_by("-created_at")

    likes = Like.objects.filter(
        user=user,
    ).select_related(
        "article__category",
        "article__author",
    ).order_by("-created_at")

    subscribed_journalists = user.subscribed_journalists.all()
    subscribed_newsletters = user.subscribed_newsletters.filter(
        status="published",
    ).select_related("author")

    context = {
        "bookmarks": bookmarks,
        "likes": likes,
        "subscribed_journalists": subscribed_journalists,
        "subscribed_newsletters": subscribed_newsletters,
        "bookmark_count": bookmarks.count(),
        "like_count": likes.count(),
        "journalist_count": subscribed_journalists.count(),
        "newsletter_count": subscribed_newsletters.count(),
        "edit_form": EditProfileForm(instance=user),
        **_footer_context(),
    }
    return render(request, "news/reader_profile.html", context)


@login_required
def journalist_dashboard(request):
    """
    GET /dashboard/

    The journalist's personal workspace. Shows their articles,
    newsletters, and subscriber count.
    """
    if request.user.role not in ("JOURNALIST", "EDITOR"):
        messages.error(request, "Access denied.")
        return redirect("home")

    section = request.GET.get("section", "articles")
    status_filter = request.GET.get("status", "")

    article_qs = Article.objects.filter(
        author=request.user,
    ).select_related("category").order_by("-updated_at")

    if status_filter in ("draft", "pending", "published"):
        article_qs = article_qs.filter(status=status_filter)

    article_paginator = Paginator(article_qs, 15)
    my_articles = article_paginator.get_page(
        request.GET.get("page"),
    )

    newsletter_qs = Newsletter.objects.filter(
        author=request.user,
    ).prefetch_related("articles").order_by("-updated_at")
    newsletter_paginator = Paginator(newsletter_qs, 15)
    my_newsletters = newsletter_paginator.get_page(
        request.GET.get("newsletter_page"),
    )

    subscribers = User.objects.filter(
        subscribed_journalists=request.user,
    )

    all_articles = Article.objects.filter(author=request.user)
    article_counts = {
        "total": all_articles.count(),
        "published": all_articles.filter(
            status="published",
        ).count(),
        "pending": all_articles.filter(
            status="pending",
        ).count(),
        "draft": all_articles.filter(status="draft").count(),
    }

    context = {
        "section": section,
        "status_filter": status_filter,
        "my_articles": my_articles,
        "my_newsletters": my_newsletters,
        "subscribers": subscribers,
        "article_counts": article_counts,
        **_footer_context(),
    }
    return render(
        request, "news/journalist_dashboard.html", context,
    )


def journalist_profile(request, pk):
    """
    GET /journalists/<pk>/

    Public profile page for a journalist showing their
    published articles and a subscribe/unsubscribe button.
    """
    journalist = get_object_or_404(
        User, pk=pk, role="JOURNALIST",
    )

    published_articles = Article.objects.filter(
        author=journalist,
        status="published",
    ).select_related("category").order_by("-published_at")

    paginator = Paginator(published_articles, 9)
    articles = paginator.get_page(request.GET.get("page"))

    published_newsletters = Newsletter.objects.filter(
        author=journalist,
        status="published",
    ).order_by("-published_at")

    is_subscribed = (
        request.user.is_authenticated
        and request.user.subscribed_journalists.filter(
            pk=journalist.pk,
        ).exists()
    )

    subscriber_count = User.objects.filter(
        subscribed_journalists=journalist,
    ).count()

    context = {
        "journalist": journalist,
        "articles": articles,
        "newsletters": published_newsletters,
        "subscribed": is_subscribed,
        "subscriber_count": subscriber_count,
        **_footer_context(),
    }
    return render(
        request, "news/journalist_profile.html", context,
    )


@login_required
def editor_dashboard(request):
    """
    GET /editor/

    Shows pending articles and newsletters for review, plus
    summary statistics.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    section = request.GET.get("section", "pending_articles")

    pending_articles = Article.objects.filter(
        status="pending",
    ).select_related(
        "author", "category", "publisher",
    ).order_by("updated_at")

    pending_newsletters = Newsletter.objects.filter(
        status="pending",
    ).select_related(
        "author", "publisher",
    ).order_by("updated_at")

    all_articles = Article.objects.select_related(
        "author", "category",
    ).order_by("-updated_at")

    journalists = User.objects.filter(
        role="JOURNALIST",
    ).prefetch_related("articles")

    stats = {
        "pending_articles": pending_articles.count(),
        "pending_newsletters": pending_newsletters.count(),
        "total_published": Article.objects.filter(
            status="published",
        ).count(),
        "total_journalists": journalists.count(),
    }

    context = {
        "section": section,
        "pending_articles": pending_articles,
        "pending_newsletters": pending_newsletters,
        "all_articles": all_articles,
        "journalists": journalists,
        "categories": Category.objects.all(),
        "tags": Tag.objects.all(),
        "stats": stats,
        **_footer_context(),
    }
    return render(
        request, "news/editor_dashboard.html", context,
    )


def _require_superuser(request):
    """
    Returns an error redirect if the user is not a superuser.
    Used at the top of every admin dashboard view.
    """
    if not request.user.is_superuser:
        messages.error(request, "Access denied.")
        return redirect("home")
    return None


@login_required
def admin_dashboard(request):
    """
    GET /admin-dashboard/

    Site-wide admin dashboard for superusers only. Shows
    platform statistics, user management, publisher management,
    and a full content overview.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    section = request.GET.get("section", "overview")

    users = User.objects.annotate(
        article_count=Count("articles", distinct=True),
    ).order_by("role", "username")

    publishers = Publisher.objects.annotate(
        journalist_count=Count("journalists", distinct=True),
        editor_count=Count("editors", distinct=True),
        article_count=Count("articles", distinct=True),
    ).order_by("name")

    article_qs = Article.objects.select_related(
        "author", "category", "publisher",
    ).order_by("-updated_at")
    article_paginator = Paginator(article_qs, 20)
    articles = article_paginator.get_page(
        request.GET.get("article_page"),
    )

    newsletter_qs = Newsletter.objects.select_related(
        "author", "publisher",
    ).order_by("-updated_at")
    newsletter_paginator = Paginator(newsletter_qs, 20)
    newsletters = newsletter_paginator.get_page(
        request.GET.get("newsletter_page"),
    )

    stats = {
        "total_users": User.objects.count(),
        "total_readers": User.objects.filter(
            role="READER",
        ).count(),
        "total_journalists": User.objects.filter(
            role="JOURNALIST",
        ).count(),
        "total_editors": User.objects.filter(
            role="EDITOR",
        ).count(),
        "total_articles": Article.objects.count(),
        "published_articles": Article.objects.filter(
            status="published",
        ).count(),
        "pending_articles": Article.objects.filter(
            status="pending",
        ).count(),
        "total_newsletters": Newsletter.objects.count(),
        "total_publishers": Publisher.objects.count(),
        "total_comments": Comment.objects.count(),
        "total_likes": Like.objects.count(),
        "total_bookmarks": Bookmark.objects.count(),
    }

    publisher_form = PublisherForm()
    create_user_form = AdminCreateUserForm()
    journalists = User.objects.filter(role="JOURNALIST")
    editors = User.objects.filter(role="EDITOR")

    context = {
        "section": section,
        "users": users,
        "publishers": publishers,
        "articles": articles,
        "newsletters": newsletters,
        "stats": stats,
        "publisher_form": publisher_form,
        "create_user_form": create_user_form,
        "journalists": journalists,
        "editors": editors,
        **_footer_context(),
    }
    return render(
        request, "news/admin_dashboard.html", context,
    )


@login_required
def admin_user_role(request, pk):
    """
    POST /admin-dashboard/users/<pk>/role/

    Changes the role of any user. Superuser only.
    Superusers cannot have their own role changed.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    user = get_object_or_404(User, pk=pk)

    if user.is_superuser:
        messages.error(
            request,
            "Cannot change the role of a superuser account.",
        )
        return redirect("/admin-dashboard/?section=users")

    if request.method == "POST":
        new_role = request.POST.get("role", "")
        valid = [r[0] for r in user.Role.choices]
        if new_role in valid:
            user.role = new_role
            user.save()
            messages.success(
                request,
                f"{user.username} is now a "
                f"{user.get_role_display()}.",
            )
        else:
            messages.error(request, "Invalid role selected.")

    return redirect("/admin-dashboard/?section=users")


@login_required
def admin_user_toggle_active(request, pk):
    """
    POST /admin-dashboard/users/<pk>/toggle-active/

    Activates or deactivates a user account. Superuser only.
    Superusers cannot deactivate themselves.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    user = get_object_or_404(User, pk=pk)

    if user == request.user:
        messages.error(
            request,
            "You cannot deactivate your own account.",
        )
        return redirect("/admin-dashboard/?section=users")

    if request.method == "POST":
        user.is_active = not user.is_active
        user.save()
        state = "activated" if user.is_active else "deactivated"
        messages.success(
            request,
            f"{user.username} has been {state}.",
        )

    return redirect("/admin-dashboard/?section=users")


@login_required
def admin_user_delete(request, pk):
    """
    POST /admin-dashboard/users/<pk>/delete/

    Permanently deletes a user account. Superuser only.
    Superusers cannot delete their own account.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    user = get_object_or_404(User, pk=pk)

    if user == request.user:
        messages.error(
            request,
            "You cannot delete your own account.",
        )
        return redirect("/admin-dashboard/?section=users")

    if user.is_superuser:
        messages.error(
            request,
            "Cannot delete another superuser account.",
        )
        return redirect("/admin-dashboard/?section=users")

    if request.method == "POST":
        username = user.username
        user.delete()
        messages.success(
            request,
            f'User "{username}" has been permanently deleted.',
        )

    return redirect("/admin-dashboard/?section=users")


@login_required
def admin_user_create(request):
    """
    POST /admin-dashboard/users/create/

    Creates a new user account from the admin dashboard.
    Superuser only. Accepts username, email, role, and
    password fields via AdminCreateUserForm.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    if request.method == "POST":
        form = AdminCreateUserForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.role = form.cleaned_data["role"]
            user.save()
            messages.success(
                request,
                f"User \"{user.username}\" created successfully "
                f"as {user.get_role_display()}.",
            )
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(
                        request,
                        f"{field}: {error}",
                    )

    return redirect("/admin-dashboard/?section=users")


@login_required
def admin_publisher_create(request):
    """
    POST /admin-dashboard/publishers/create/

    Creates a new publisher. Superuser only.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    if request.method == "POST":
        form = PublisherForm(request.POST, request.FILES)
        if form.is_valid():
            publisher = form.save()
            messages.success(
                request,
                f'Publisher "{publisher.name}" created.',
            )
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")

    return redirect("admin_dashboard")


@login_required
def admin_publisher_edit(request, pk):
    """
    GET  /admin-dashboard/publishers/<pk>/edit/
    POST /admin-dashboard/publishers/<pk>/edit/

    Edits an existing publisher. Superuser only.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    publisher = get_object_or_404(Publisher, pk=pk)

    if request.method == "POST":
        form = PublisherForm(
            request.POST, request.FILES, instance=publisher,
        )
        if form.is_valid():
            form.save()
            messages.success(
                request,
                f'Publisher "{publisher.name}" updated.',
            )
            return redirect("admin_dashboard")
    else:
        form = PublisherForm(instance=publisher)

    context = {
        "form": form,
        "publisher": publisher,
        "action": f"Edit Publisher — {publisher.name}",
        **_footer_context(),
    }
    return render(request, "news/simple_form.html", context)


@login_required
def admin_publisher_delete(request, pk):
    """
    POST /admin-dashboard/publishers/<pk>/delete/

    Deletes a publisher. Superuser only.
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    publisher = get_object_or_404(Publisher, pk=pk)

    if request.method == "POST":
        name = publisher.name
        publisher.delete()
        messages.success(
            request,
            f'Publisher "{name}" deleted.',
        )

    return redirect("admin_dashboard")


@login_required
def admin_publisher_members(request, pk):
    """
    POST /admin-dashboard/publishers/<pk>/members/

    Adds or removes a journalist or editor from a publisher.
    Superuser only.

    Expects POST fields:
        action  — "add" or "remove"
        role    — "journalist" or "editor"
        user_id — pk of the user to add or remove
    """
    denied = _require_superuser(request)
    if denied:
        return denied

    publisher = get_object_or_404(Publisher, pk=pk)

    if request.method == "POST":
        action = request.POST.get("action")
        role = request.POST.get("role")
        user_id = request.POST.get("user_id")
        member = get_object_or_404(User, pk=user_id)

        if role == "journalist":
            m2m = publisher.journalists
            role_label = "Journalist"
        elif role == "editor":
            m2m = publisher.editors
            role_label = "Editor"
        else:
            messages.error(request, "Invalid role.")
            return redirect(
                "/admin-dashboard/?section=publishers"
            )

        if action == "add":
            m2m.add(member)
            messages.success(
                request,
                f"{member.username} added to "
                f"{publisher.name} as {role_label}.",
            )
        elif action == "remove":
            m2m.remove(member)
            messages.success(
                request,
                f"{member.username} removed from "
                f"{publisher.name}.",
            )
        else:
            messages.error(request, "Invalid action.")

    return redirect("/admin-dashboard/?section=publishers")


@login_required
def publisher_create(request):
    """
    GET  /publishers/create/
    POST /publishers/create/

    Allows editors to create a new publisher entity from the
    editor dashboard without needing the admin backpanel.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    if request.method == "POST":
        form = PublisherForm(request.POST, request.FILES)
        if form.is_valid():
            publisher = form.save()
            publisher.editors.add(request.user)
            messages.success(
                request,
                f'Publisher "{publisher.name}" created successfully.',
            )
            return redirect("editor_dashboard")
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{field}: {error}")
            return redirect("editor_dashboard")

    form = PublisherForm()
    context = {
        "form": form,
        **_footer_context(),
    }
    return render(request, "news/publisher_form.html", context)


def search(request):
    """
    GET /search/?q=<query>

    Searches published articles by title, excerpt, content,
    author first/last name, author username, publisher name,
    category name, and tag name.

    Newsletters are searched by title, author name, and
    publisher name.
    """
    query = request.GET.get("q", "").strip()
    filter_category = request.GET.get("category", "")
    filter_type = request.GET.get("type", "")
    sort = request.GET.get("sort", "latest")

    order = (
        "published_at" if sort == "oldest" else "-published_at"
    )

    articles = Article.objects.none()
    newsletters = Newsletter.objects.none()

    article_qs = Article.objects.filter(
        status="published",
    ).select_related(
        "author", "category", "publisher",
    ).prefetch_related("tags").distinct()

    if query:
        article_qs = article_qs.filter(
            Q(title__icontains=query)
            | Q(excerpt__icontains=query)
            | Q(content__icontains=query)
            | Q(author__first_name__icontains=query)
            | Q(author__last_name__icontains=query)
            | Q(author__username__icontains=query)
            | Q(publisher__name__icontains=query)
            | Q(tags__name__icontains=query)
            | Q(category__name__icontains=query)
        )

    if filter_category:
        article_qs = article_qs.filter(
            category_id=filter_category,
        )

    if filter_type != "newsletters":
        articles = article_qs.order_by(order)

    newsletter_qs = Newsletter.objects.filter(
        status="published",
    ).select_related("author").order_by(order)

    if query:
        newsletter_qs = newsletter_qs.filter(
            Q(title__icontains=query)
            | Q(author__first_name__icontains=query)
            | Q(author__last_name__icontains=query)
            | Q(author__username__icontains=query)
            | Q(publisher__name__icontains=query)
        )

    if filter_type != "articles":
        newsletters = newsletter_qs

    article_paginator = Paginator(articles, 9)
    newsletter_paginator = Paginator(newsletters, 9)

    context = {
        "query": query,
        "articles": article_paginator.get_page(
            request.GET.get("page"),
        ),
        "newsletters": newsletter_paginator.get_page(
            request.GET.get("newsletter_page"),
        ),
        "categories": Category.objects.all(),
        "filter_category": filter_category,
        "filter_type": filter_type,
        "sort": sort,
        **_footer_context(),
    }
    return render(request, "news/search.html", context)


@login_required
def category_create(request):
    """
    GET  /categories/create/
    POST /categories/create/

    Editor only.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            category = form.save()
            messages.success(
                request,
                f'Category "{category.name}" created.',
            )
            return redirect("editor_dashboard")
    else:
        form = CategoryForm()

    context = {
        "form": form,
        "action": "Create Category",
        **_footer_context(),
    }
    return render(request, "news/simple_form.html", context)


@login_required
def tag_create(request):
    """
    GET  /tags/create/
    POST /tags/create/

    Editor only.
    """
    denied = _require_editor(request)
    if denied:
        return denied

    if request.method == "POST":
        form = TagForm(request.POST)
        if form.is_valid():
            tag = form.save()
            messages.success(
                request, f'Tag "#{tag.name}" created.',
            )
            return redirect("editor_dashboard")
    else:
        form = TagForm()

    context = {
        "form": form,
        "action": "Create Tag",
        **_footer_context(),
    }
    return render(request, "news/simple_form.html", context)
