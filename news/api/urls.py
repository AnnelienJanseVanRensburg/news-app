from django.urls import path, include
from rest_framework.routers import DefaultRouter
from news.api.views.auth_views import register, login, logout
from news.api.views.article_views import ArticleViewSet
from news.api.views.newsletter_views import NewsletterViewSet
from news.api.views.other_views import (
    PublisherViewSet,
    CategoryViewSet,
    TagViewSet,
)

router = DefaultRouter()
router.register(r"articles", ArticleViewSet, basename="article")
router.register(
    r"newsletters", NewsletterViewSet, basename="newsletter",
)
router.register(
    r"publishers", PublisherViewSet, basename="publisher",
)
router.register(
    r"categories", CategoryViewSet, basename="category",
)
router.register(r"tags", TagViewSet, basename="tag")

urlpatterns = [
    path("auth/register/", register, name="api_register"),
    path("auth/login/", login, name="api_login"),
    path("auth/logout/", logout, name="api_logout"),
    path("", include(router.urls)),
]
