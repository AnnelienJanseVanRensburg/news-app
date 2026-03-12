"""
API tests for the Daily News REST API.

Covers:
  - Authentication (register, login, logout)
  - Article CRUD + workflow (submit, approve, reject)
  - Newsletter CRUD + workflow
  - Publisher, Category, Tag read/write permissions

All tests use DRF's APIClient with token authentication.
Each test class sets up its own users and data in setUp()
so tests are fully isolated.
"""

from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework.authtoken.models import Token
from rest_framework import status
from news.models import (
    CustomUser,
    Article,
    Newsletter,
    Publisher,
    Category,
    Tag,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def make_user(username, role=CustomUser.Role.READER, password="pass1234!"):
    user = CustomUser.objects.create_user(
        username=username,
        email=f"{username}@test.com",
        password=password,
        role=role,
    )
    return user


def auth_client(user):
    token, _ = Token.objects.get_or_create(user=user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")
    return client


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------

class RegisterAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/auth/register/"

    def test_register_success(self):
        data = {
            "username": "newuser",
            "email": "newuser@test.com",
            "password": "StrongPass1!",
            "password2": "StrongPass1!",
            "role": "READER",
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", response.data)
        self.assertIn("user", response.data)
        self.assertEqual(
            response.data["user"]["username"], "newuser",
        )

    def test_register_password_mismatch(self):
        data = {
            "username": "baduser",
            "email": "bad@test.com",
            "password": "StrongPass1!",
            "password2": "Different1!",
            "role": "READER",
        }
        response = self.client.post(self.url, data)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )

    def test_register_duplicate_username(self):
        make_user("existing")
        data = {
            "username": "existing",
            "email": "other@test.com",
            "password": "StrongPass1!",
            "password2": "StrongPass1!",
            "role": "READER",
        }
        response = self.client.post(self.url, data)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )

    def test_register_missing_fields(self):
        response = self.client.post(self.url, {})
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )


class LoginAPITest(TestCase):

    def setUp(self):
        self.client = APIClient()
        self.url = "/api/auth/login/"
        self.user = make_user("loginuser")

    def test_login_success(self):
        response = self.client.post(
            self.url,
            {"username": "loginuser", "password": "pass1234!"},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("token", response.data)

    def test_login_wrong_password(self):
        response = self.client.post(
            self.url,
            {"username": "loginuser", "password": "wrongpass"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_401_UNAUTHORIZED,
        )

    def test_login_missing_fields(self):
        response = self.client.post(self.url, {"username": "loginuser"})
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )

    def test_login_unauthenticated_returns_token(self):
        response = self.client.post(
            self.url,
            {"username": "loginuser", "password": "pass1234!"},
        )
        token = response.data.get("token")
        self.assertTrue(token)
        self.assertTrue(
            Token.objects.filter(key=token).exists()
        )


class LogoutAPITest(TestCase):

    def setUp(self):
        self.user = make_user("logoutuser")
        self.client = auth_client(self.user)
        self.url = "/api/auth/logout/"

    def test_logout_success(self):
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            Token.objects.filter(user=self.user).exists()
        )

    def test_logout_unauthenticated(self):
        anon = APIClient()
        response = anon.post(self.url)
        self.assertEqual(
            response.status_code, status.HTTP_401_UNAUTHORIZED,
        )

    def test_token_invalid_after_logout(self):
        self.client.post(self.url)
        response = self.client.get("/api/articles/")
        self.assertEqual(
            response.status_code, status.HTTP_401_UNAUTHORIZED,
        )


# ---------------------------------------------------------------------------
# Articles
# ---------------------------------------------------------------------------

class ArticleListAPITest(TestCase):

    def setUp(self):
        self.reader = make_user("reader", CustomUser.Role.READER)
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.publisher = Publisher.objects.create(name="Daily News")
        self.category = Category.objects.create(name="Tech")
        self.published = Article.objects.create(
            title="Published",
            content="Content",
            author=self.journalist,
            publisher=self.publisher,
            category=self.category,
            status="published",
        )
        self.draft = Article.objects.create(
            title="Draft",
            content="Content",
            author=self.journalist,
            publisher=self.publisher,
            category=self.category,
            status="draft",
        )

    def test_reader_sees_only_published(self):
        client = auth_client(self.reader)
        response = client.get("/api/articles/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        titles = [a["title"] for a in response.data]
        self.assertIn("Published", titles)
        self.assertNotIn("Draft", titles)

    def test_journalist_sees_own_drafts(self):
        client = auth_client(self.journalist)
        response = client.get("/api/articles/")
        titles = [a["title"] for a in response.data]
        self.assertIn("Draft", titles)

    def test_unauthenticated_denied(self):
        response = APIClient().get("/api/articles/")
        self.assertEqual(
            response.status_code, status.HTTP_401_UNAUTHORIZED,
        )


class ArticleCreateAPITest(TestCase):

    def setUp(self):
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.reader = make_user("reader", CustomUser.Role.READER)
        self.publisher = Publisher.objects.create(name="Daily News")
        self.publisher.journalists.add(self.journalist)
        self.category = Category.objects.create(name="Tech")
        self.url = "/api/articles/"

    def test_journalist_can_create(self):
        client = auth_client(self.journalist)
        data = {
            "title": "New Article",
            "excerpt": "A brief summary.",
            "content": "Body text",
            "category": self.category.pk,
            "publisher": self.publisher.pk,
        }
        response = client.post(self.url, data)
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
        )
        self.assertEqual(
            Article.objects.filter(title="New Article").count(), 1,
        )

    def test_reader_cannot_create(self):
        client = auth_client(self.reader)
        data = {
            "title": "Reader Article",
            "excerpt": "Summary.",
            "content": "Body",
            "category": self.category.pk,
            "publisher": self.publisher.pk,
        }
        response = client.post(self.url, data)
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_author_set_to_request_user(self):
        client = auth_client(self.journalist)
        data = {
            "title": "Authorship Test",
            "excerpt": "Summary.",
            "content": "Body",
            "category": self.category.pk,
            "publisher": self.publisher.pk,
        }
        client.post(self.url, data)
        article = Article.objects.get(title="Authorship Test")
        self.assertEqual(article.author, self.journalist)

    def test_create_missing_required_fields(self):
        client = auth_client(self.journalist)
        response = client.post(self.url, {"title": "No content"})
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )


class ArticleUpdateDeleteAPITest(TestCase):

    def setUp(self):
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.other_journalist = make_user(
            "other", CustomUser.Role.JOURNALIST,
        )
        self.editor = make_user("editor", CustomUser.Role.EDITOR)
        self.publisher = Publisher.objects.create(name="Daily News")
        self.category = Category.objects.create(name="Tech")
        self.article = Article.objects.create(
            title="Original Title",
            content="Original content",
            author=self.journalist,
            publisher=self.publisher,
            category=self.category,
            status="draft",
        )
        self.url = f"/api/articles/{self.article.pk}/"

    def test_owner_can_update(self):
        client = auth_client(self.journalist)
        response = client.patch(self.url, {"title": "Updated Title"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.article.refresh_from_db()
        self.assertEqual(self.article.title, "Updated Title")

    def test_editor_can_update(self):
        client = auth_client(self.editor)
        response = client.patch(self.url, {"title": "Editor Edit"})
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_other_journalist_cannot_update(self):
        client = auth_client(self.other_journalist)
        response = client.patch(
            self.url, {"title": "Sneaky Edit"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_owner_can_delete(self):
        client = auth_client(self.journalist)
        response = client.delete(self.url)
        self.assertEqual(
            response.status_code, status.HTTP_204_NO_CONTENT,
        )
        self.assertFalse(
            Article.objects.filter(pk=self.article.pk).exists()
        )

    def test_other_journalist_cannot_delete(self):
        client = auth_client(self.other_journalist)
        response = client.delete(self.url)
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )


class ArticleWorkflowAPITest(TestCase):

    def setUp(self):
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.editor = make_user("editor", CustomUser.Role.EDITOR)
        self.reader = make_user("reader", CustomUser.Role.READER)
        self.publisher = Publisher.objects.create(name="Daily News")
        self.category = Category.objects.create(name="Tech")
        self.article = Article.objects.create(
            title="Workflow Article",
            content="Content",
            author=self.journalist,
            publisher=self.publisher,
            category=self.category,
            status="draft",
        )

    def test_journalist_can_submit(self):
        client = auth_client(self.journalist)
        url = f"/api/articles/{self.article.pk}/submit/"
        response = client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, "pending")

    def test_cannot_submit_already_pending(self):
        self.article.status = "pending"
        self.article.save()
        client = auth_client(self.journalist)
        url = f"/api/articles/{self.article.pk}/submit/"
        response = client.post(url)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )

    def test_editor_can_approve(self):
        self.article.status = "pending"
        self.article.save()
        client = auth_client(self.editor)
        url = f"/api/articles/{self.article.pk}/approve/"
        response = client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, "published")

    def test_journalist_cannot_approve(self):
        self.article.status = "pending"
        self.article.save()
        client = auth_client(self.journalist)
        url = f"/api/articles/{self.article.pk}/approve/"
        response = client.post(url)
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_editor_can_reject_with_note(self):
        self.article.status = "pending"
        self.article.save()
        client = auth_client(self.editor)
        url = f"/api/articles/{self.article.pk}/reject/"
        response = client.post(url, {"note": "Needs more detail."})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.article.refresh_from_db()
        self.assertEqual(self.article.status, "draft")
        self.assertEqual(
            self.article.rejection_note, "Needs more detail.",
        )

    def test_reject_clears_on_resubmit(self):
        self.article.status = "pending"
        self.article.save()
        editor_client = auth_client(self.editor)
        editor_client.post(
            f"/api/articles/{self.article.pk}/reject/",
            {"note": "Fix this."},
        )
        journalist_client = auth_client(self.journalist)
        journalist_client.post(
            f"/api/articles/{self.article.pk}/submit/",
        )
        self.article.refresh_from_db()
        self.assertEqual(self.article.rejection_note, "")

    def test_reader_cannot_submit(self):
        client = auth_client(self.reader)
        url = f"/api/articles/{self.article.pk}/submit/"
        response = client.post(url)
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_cannot_approve_draft(self):
        client = auth_client(self.editor)
        url = f"/api/articles/{self.article.pk}/approve/"
        response = client.post(url)
        self.assertEqual(
            response.status_code, status.HTTP_400_BAD_REQUEST,
        )


# ---------------------------------------------------------------------------
# Newsletters
# ---------------------------------------------------------------------------

class NewsletterWorkflowAPITest(TestCase):

    def setUp(self):
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.editor = make_user("editor", CustomUser.Role.EDITOR)
        self.publisher = Publisher.objects.create(name="Daily News")
        self.newsletter = Newsletter.objects.create(
            title="Weekly Digest",
            description="Summary",
            author=self.journalist,
            publisher=self.publisher,
            status="draft",
        )

    def test_journalist_can_create_newsletter(self):
        client = auth_client(self.journalist)
        data = {
            "title": "New Newsletter",
            "description": "Desc",
            "publisher": self.publisher.pk,
        }
        response = client.post("/api/newsletters/", data)
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
        )

    def test_submit_approve_cycle(self):
        j_client = auth_client(self.journalist)
        e_client = auth_client(self.editor)
        pk = self.newsletter.pk

        response = j_client.post(f"/api/newsletters/{pk}/submit/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = e_client.post(f"/api/newsletters/{pk}/approve/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.newsletter.refresh_from_db()
        self.assertEqual(self.newsletter.status, "published")

    def test_reject_with_note(self):
        self.newsletter.status = "pending"
        self.newsletter.save()
        client = auth_client(self.editor)
        response = client.post(
            f"/api/newsletters/{self.newsletter.pk}/reject/",
            {"note": "Too short."},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.newsletter.refresh_from_db()
        self.assertEqual(self.newsletter.status, "draft")
        fresh = Newsletter.objects.get(pk=self.newsletter.pk)
        self.assertEqual(fresh.rejection_note, "Too short.")


# ---------------------------------------------------------------------------
# Publishers
# ---------------------------------------------------------------------------

class PublisherAPITest(TestCase):

    def setUp(self):
        self.editor = make_user("editor", CustomUser.Role.EDITOR)
        self.reader = make_user("reader", CustomUser.Role.READER)
        self.publisher = Publisher.objects.create(
            name="Test Publisher",
        )

    def test_reader_can_list_publishers(self):
        client = auth_client(self.reader)
        response = client.get("/api/publishers/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_editor_can_create_publisher(self):
        client = auth_client(self.editor)
        response = client.post(
            "/api/publishers/", {"name": "New Publisher"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
        )

    def test_reader_cannot_create_publisher(self):
        client = auth_client(self.reader)
        response = client.post(
            "/api/publishers/", {"name": "Sneaky Publisher"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_editor_can_delete_publisher(self):
        client = auth_client(self.editor)
        response = client.delete(
            f"/api/publishers/{self.publisher.pk}/",
        )
        self.assertEqual(
            response.status_code, status.HTTP_204_NO_CONTENT,
        )


# ---------------------------------------------------------------------------
# Categories & Tags
# ---------------------------------------------------------------------------

class CategoryTagAPITest(TestCase):

    def setUp(self):
        self.editor = make_user("editor", CustomUser.Role.EDITOR)
        self.journalist = make_user(
            "journalist", CustomUser.Role.JOURNALIST,
        )
        self.category, _ = Category.objects.get_or_create(name="Sports")
        self.tag = Tag.objects.create(name="Football")

    def test_journalist_can_list_categories(self):
        client = auth_client(self.journalist)
        response = client.get("/api/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_journalist_cannot_create_category(self):
        client = auth_client(self.journalist)
        response = client.post(
            "/api/categories/",
            {"name": "New Cat"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_editor_can_create_category(self):
        client = auth_client(self.editor)
        response = client.post(
            "/api/categories/",
            {"name": "Gardening"},
        )
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
        )

    def test_journalist_can_list_tags(self):
        client = auth_client(self.journalist)
        response = client.get("/api/tags/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_journalist_cannot_create_tag(self):
        client = auth_client(self.journalist)
        response = client.post("/api/tags/", {"name": "New Tag"})
        self.assertEqual(
            response.status_code, status.HTTP_403_FORBIDDEN,
        )

    def test_editor_can_create_tag(self):
        client = auth_client(self.editor)
        response = client.post("/api/tags/", {"name": "Rugby"})
        self.assertEqual(
            response.status_code, status.HTTP_201_CREATED,
        )
