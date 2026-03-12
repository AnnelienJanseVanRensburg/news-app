from django.apps import AppConfig


class NewsConfig(AppConfig):
    """
    Application configuration for the news app.

    The ready() method is called once Django has fully loaded.
    We import the models module here to ensure the post_save
    signal defined in custom_user.py is connected at startup.
    Without this, Django may not import custom_user.py in time
    and the signal receiver would never be registered.
    """

    default_auto_field = "django.db.models.BigAutoField"
    name = "news"

    def ready(self):
        import news.models  # noqa: F401
