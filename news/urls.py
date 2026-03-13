from django.urls import path
from django.contrib.auth import views as auth_views
from news.views.auth_views import register, login, logout
from news.views.article_views import (
    home,
    article_list,
    article_detail,
    article_create,
    article_edit,
    article_delete,
    article_submit,
    article_approve,
    article_reject,
)
from news.views.newsletter_views import (
    newsletter_list,
    newsletter_detail,
    newsletter_create,
    newsletter_edit,
    newsletter_submit,
    newsletter_approve,
    newsletter_reject,
)
from news.views.other_views import (
    subscribe_journalist,
    unsubscribe_journalist,
    subscribe_newsletter,
    unsubscribe_newsletter,
    toggle_bookmark,
    toggle_like,
    add_comment,
    add_newsletter_comment,
    my_bookmarks,
    reader_profile,
    edit_profile,
    admin_dashboard,
    admin_user_role,
    admin_user_toggle_active,
    admin_user_delete,
    admin_user_create,
    admin_publisher_create,
    admin_publisher_edit,
    admin_publisher_delete,
    admin_publisher_members,
    journalist_dashboard,
    journalist_profile,
    editor_dashboard,
    publisher_create,
    search,
    category_create,
    tag_create,
)

urlpatterns = [
    path("", home, name="home"),

    path("register/", register, name="register"),
    path("login/", login, name="login"),
    path("logout/", logout, name="logout"),

    # Password reset — Django's built-in views with custom templates.
    # Four URLs are required, one for each step of the reset flow.
    path(
        "password-reset/",
        auth_views.PasswordResetView.as_view(
            template_name="news/password_reset.html",
            email_template_name="news/password_reset_email.txt",
            subject_template_name=(
                "news/password_reset_subject.txt"
            ),
        ),
        name="password_reset",
    ),
    path(
        "password-reset/done/",
        auth_views.PasswordResetDoneView.as_view(
            template_name="news/password_reset_done.html",
        ),
        name="password_reset_done",
    ),
    path(
        "password-reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(
            template_name="news/password_reset_confirm.html",
        ),
        name="password_reset_confirm",
    ),
    path(
        "password-reset/complete/",
        auth_views.PasswordResetCompleteView.as_view(
            template_name="news/password_reset_complete.html",
        ),
        name="password_reset_complete",
    ),

    path("articles/", article_list, name="articles"),
    path(
        "articles/create/",
        article_create,
        name="article_create",
    ),
    path(
        "articles/<int:pk>/",
        article_detail,
        name="article_detail",
    ),
    path(
        "articles/<int:pk>/edit/",
        article_edit,
        name="article_edit",
    ),
    path(
        "articles/<int:pk>/delete/",
        article_delete,
        name="article_delete",
    ),
    path(
        "articles/<int:pk>/submit/",
        article_submit,
        name="article_submit",
    ),
    path(
        "articles/<int:pk>/approve/",
        article_approve,
        name="article_approve",
    ),
    path(
        "articles/<int:pk>/reject/",
        article_reject,
        name="article_reject",
    ),
    path(
        "articles/<int:pk>/bookmark/",
        toggle_bookmark,
        name="toggle_bookmark",
    ),
    path(
        "articles/<int:pk>/like/",
        toggle_like,
        name="toggle_like",
    ),
    path(
        "articles/<int:pk>/comment/",
        add_comment,
        name="add_comment",
    ),

    path("newsletters/", newsletter_list, name="newsletters"),
    path(
        "newsletters/create/",
        newsletter_create,
        name="newsletter_create",
    ),
    path(
        "newsletters/<int:pk>/",
        newsletter_detail,
        name="newsletter_detail",
    ),
    path(
        "newsletters/<int:pk>/edit/",
        newsletter_edit,
        name="newsletter_edit",
    ),
    path(
        "newsletters/<int:pk>/submit/",
        newsletter_submit,
        name="newsletter_submit",
    ),
    path(
        "newsletters/<int:pk>/approve/",
        newsletter_approve,
        name="newsletter_approve",
    ),
    path(
        "newsletters/<int:pk>/reject/",
        newsletter_reject,
        name="newsletter_reject",
    ),
    path(
        "newsletters/<int:pk>/subscribe/",
        subscribe_newsletter,
        name="subscribe_newsletter",
    ),
    path(
        "newsletters/<int:pk>/unsubscribe/",
        unsubscribe_newsletter,
        name="unsubscribe_newsletter",
    ),
    path(
        "newsletters/<int:pk>/comment/",
        add_newsletter_comment,
        name="add_newsletter_comment",
    ),

    path(
        "journalists/<int:pk>/subscribe/",
        subscribe_journalist,
        name="subscribe_journalist",
    ),
    path(
        "journalists/<int:pk>/unsubscribe/",
        unsubscribe_journalist,
        name="unsubscribe_journalist",
    ),
    path(
        "journalists/<int:pk>/",
        journalist_profile,
        name="journalist_profile",
    ),

    path("bookmarks/", my_bookmarks, name="my_bookmarks"),
    path("profile/", reader_profile, name="reader_profile"),
    path("profile/edit/", edit_profile, name="edit_profile"),
    path(
        "admin-dashboard/",
        admin_dashboard,
        name="admin_dashboard",
    ),
    path(
        "admin-dashboard/users/<int:pk>/role/",
        admin_user_role,
        name="admin_user_role",
    ),
    path(
        "admin-dashboard/users/<int:pk>/toggle-active/",
        admin_user_toggle_active,
        name="admin_user_toggle_active",
    ),
    path(
        "admin-dashboard/users/<int:pk>/delete/",
        admin_user_delete,
        name="admin_user_delete",
    ),
    path(
        "admin-dashboard/users/create/",
        admin_user_create,
        name="admin_user_create",
    ),
    path(
        "admin-dashboard/publishers/create/",
        admin_publisher_create,
        name="admin_publisher_create",
    ),
    path(
        "admin-dashboard/publishers/<int:pk>/edit/",
        admin_publisher_edit,
        name="admin_publisher_edit",
    ),
    path(
        "admin-dashboard/publishers/<int:pk>/delete/",
        admin_publisher_delete,
        name="admin_publisher_delete",
    ),
    path(
        "admin-dashboard/publishers/<int:pk>/members/",
        admin_publisher_members,
        name="admin_publisher_members",
    ),
    path(
        "dashboard/",
        journalist_dashboard,
        name="journalist_dashboard",
    ),
    path("editor/", editor_dashboard, name="editor_dashboard"),
    path("publishers/create/", publisher_create, name="publisher_create"),
    path("search/", search, name="search"),
    path(
        "categories/create/",
        category_create,
        name="category_create",
    ),
    path("tags/create/", tag_create, name="tag_create"),
]
