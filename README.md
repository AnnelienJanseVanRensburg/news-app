# Daily News — Django Capstone Project

A full-stack news publishing platform built with Django and MariaDB. Users can register as readers or journalists. Journalists can write and submit articles and newsletters for editorial review. Editors approve content before it goes live. Readers can browse published content, bookmark articles, leave likes and comments, and subscribe to journalists and newsletters.
Includes a RESTful API built with Django REST Framework.

## Features

- User registration and login (reader or journalist roles)
- Password reset via email with time-limited tokens (expires after 10 minutes)
- Journalists can create, edit, and submit articles and newsletters
- Editors can approve or reject submitted content from a dedicated dashboard
- Email notifications sent to journalists on approval or rejection
- Readers can bookmark, like, and comment on published articles and newsletters
- Readers can subscribe to journalists and newsletters
- Trending articles section based on likes in the last 24 hours
- Full-text search across articles by title, author, category, tag, and publisher
- Role-based access control using Django groups and permissions
- RESTful API built with Django REST Framework (token authentication)

## Requirements

- Python 3.10+
- MariaDB or MySQL

## Installation

1. Open a terminal and clone the repository, then navigate into the project folder:
    ```
    git clone <repository-url>
    cd News-App
    ```

2. Create and activate a virtual environment:
    ```
    python -m venv venv
    venv\Scripts\activate
    ```

3. Install dependencies:
    ```
    pip install -r requirements.txt
    ```

4. Create a `.env` file in the `newsapp/` directory with the following:
    ```
    SECRET_KEY=your-secret-key
    DEBUG=True
    DB_NAME=news_app
    DB_USER=root
    DB_PASSWORD=your-db-password
    DB_HOST=localhost
    DB_PORT=3306
    EMAIL_HOST_USER=yourgmail@gmail.com
    EMAIL_HOST_PASSWORD=your-gmail-app-password
    SITE_URL=http://localhost:8000
    ```

    Note: `EMAIL_HOST_PASSWORD` must be a Gmail App Password, not your
    regular Gmail password. To generate one:
    - Go to your Google Account at https://myaccount.google.com/
    - Go to Security and ensure 2-Step Verification is turned on
    - Search for App Passwords
    - Create a new App Password, name it "Django"
    - Copy the 16-character password into your `.env` file

5. Create the database in MariaDB. Open a new terminal and log in using the
   following command, then enter your root password when prompted:
    ```
    mysql -u root -p
    ```
    Once logged in, run the following SQL command to create the database:
    ```sql
    CREATE DATABASE news_app CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
    ```
    Then exit:
    ```sql
    EXIT;
    ```

6. Run migrations:
    ```
    python manage.py migrate
    ```
    Note: Migrations automatically seed an Uncategorised default category and
    eight preset categories (Politics, Technology, Business, Sports,
    Entertainment, Science, Health, Weather).

7. Create a superuser for the admin panel:
    ```
    python manage.py createsuperuser
    ```

8. Run the development server:
    ```
    python manage.py runserver
    ```

9. Visit `http://127.0.0.1:8000/` in your browser.

## Usage

- Register as a **Reader** to browse, search, bookmark, like, and comment on
  published articles and newsletters
- Register as a **Journalist** to create and submit articles and newsletters
  for editorial review
- Access the admin panel at `http://127.0.0.1:8000/admin/` to manage users,
  assign users to publishers, and perform other administrative tasks

## REST API

The API is available at `http://127.0.0.1:8000/api/` and uses token authentication.

| Endpoint | Method | Description |
|---|---|---|
| `/api/auth/register/` | POST | Register a new user |
| `/api/auth/login/` | POST | Obtain an auth token |
| `/api/auth/logout/` | POST | Invalidate the auth token |
| `/api/articles/` | GET, POST | List or create articles |
| `/api/articles/{id}/submit/` | POST | Submit an article for review |
| `/api/articles/{id}/approve/` | POST | Publish an article (Editor only) |
| `/api/articles/{id}/reject/` | POST | Reject an article (Editor only) |
| `/api/newsletters/` | GET, POST | List or create newsletters |
| `/api/newsletters/{id}/submit/` | POST | Submit a newsletter for review |
| `/api/newsletters/{id}/approve/` | POST | Publish a newsletter (Editor only) |
| `/api/newsletters/{id}/reject/` | POST | Reject a newsletter (Editor only) |
| `/api/publishers/` | GET, POST | List or create publishers |
| `/api/categories/` | GET, POST | List or create categories |
| `/api/tags/` | GET, POST | List or create tags |

Include the token in the `Authorization` header for all authenticated requests:
```
Authorization: Token <your-token>
```

> **Note on the Editor role:** The Editor role cannot be selected at
> registration. It must be assigned to a user by a superuser through the
> Django admin panel at `/admin/`. Once assigned, the user can access the
> editor dashboard at `/editor/` to approve or reject submitted content.

## Article & Newsletter Workflow

Content follows a three-step approval workflow:
```
Draft → Pending Review → Published
```
A Journalist creates content (Draft), submits it for review (Pending Review),
and an Editor approves it from the editor dashboard (Published). Only published
content is visible to Readers.

## Password Reset

Password reset emails are sent via Gmail SMTP. Make sure `EMAIL_HOST_USER`
and `EMAIL_HOST_PASSWORD` are set in your `.env` file as described above,
and that `PASSWORD_RESET_TIMEOUT = 600` is set in `newsapp/settings.py`.
The reset link expires after 10 minutes.

## Running Tests

```
python manage.py test news
```
The test suite contains 111 tests covering all models and the REST API.
Expected output:
```
Ran 111 tests in X.XXXs

OK
```

## Project Structure

```
News-App/
    newsapp/
        settings.py
        urls.py
    news/
        migrations/
        models/
            custom_user.py
            publisher.py
            category.py
            tag.py
            article.py
            newsletter.py
            approval_log.py
            bookmark.py
            like.py
            comment.py
        api/
            permissions.py
            serializers/
                category_serializer.py
                tag_serializer.py
                publisher_serializer.py
                user_serializer.py
                article_serializer.py
                newsletter_serializer.py
                bookmark_serializer.py
                like_serializer.py
                comment_serializer.py
            views/
                auth_views.py
                article_views.py
                newsletter_views.py
                other_views.py
            urls.py
        views/
            auth_views.py
            article_views.py
            newsletter_views.py
            other_views.py
        templates/news/
            emails/
                notification_approved.txt
                notification_rejected.txt
        static/news/
        forms.py
        urls.py
        utils.py
        tests/
            test_custom_user.py
            test_publisher.py
            test_category.py
            test_tag.py
            test_article.py
            test_newsletter.py
            test_approval_log.py
            test_api.py
    requirements.txt
    manage.py
    .example.env
```
