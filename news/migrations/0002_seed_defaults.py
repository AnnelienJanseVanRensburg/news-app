from django.db import migrations


def forwards(apps, schema_editor):
    """
    Seeds the three default Django Groups and the Uncategorised
    category required for the app to function correctly.

    Groups are created first. The Uncategorised category must be
    the first category inserted so it receives PK=1, matching the
    default=1 on the Article.category ForeignKey.

    get_or_create() makes every operation safe to run more than
    once — if the data already exists it is skipped silently.
    """
    Group = apps.get_model("auth", "Group")
    Category = apps.get_model("news", "Category")

    for name in ("Reader", "Journalist", "Editor"):
        Group.objects.get_or_create(name=name)

    Category.objects.get_or_create(
        name="Uncategorised",
        defaults={
            "description": (
                "Default category for articles that have not "
                "been assigned to a specific category."
            ),
        },
    )


def backwards(apps, schema_editor):
    """
    Reverses the seeded data. Should only be run on an empty
    database — rolling back while articles exist will leave
    broken FK references on Article.category.
    """
    Group = apps.get_model("auth", "Group")
    Category = apps.get_model("news", "Category")

    for name in ("Reader", "Journalist", "Editor"):
        Group.objects.filter(name=name).delete()

    Category.objects.filter(name="Uncategorised").delete()


class Migration(migrations.Migration):
    """
    Data migration: seeds default Groups and the Uncategorised
    category. Must run after 0001_initial so all tables exist.
    """

    dependencies = [
        ("news", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
