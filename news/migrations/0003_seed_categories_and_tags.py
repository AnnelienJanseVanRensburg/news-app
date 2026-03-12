from django.db import migrations


PRESET_CATEGORIES = [
    (
        "Politics",
        "News covering government, elections, and political events.",
    ),
    (
        "Technology",
        "News covering software, hardware, AI, and the tech industry.",
    ),
    (
        "Business",
        "News covering markets, companies, economy, and finance.",
    ),
    (
        "Sports",
        "News covering local and international sport events.",
    ),
    (
        "Entertainment",
        "News covering film, music, television, and celebrity.",
    ),
    (
        "Science",
        "News covering research, discoveries, and the natural world.",
    ),
    (
        "Health",
        "News covering medicine, wellness, and public health.",
    ),
    (
        "Weather",
        "Weather reports, forecasts, and climate news.",
    ),
]

PRESET_TAGS = [
    "Breaking News",
    "Opinion",
    "Analysis",
    "Interview",
    "Investigation",
    "Local",
    "International",
    "Economy",
    "Climate",
    "Education",
    "Crime",
    "Culture",
    "Travel",
    "Food",
    "Lifestyle",
]


def forwards(apps, schema_editor):
    """
    Seeds 8 preset categories and 15 preset tags.

    Uncategorised already exists from 0002. get_or_create()
    makes every operation safe to run more than once.
    """
    Category = apps.get_model("news", "Category")
    Tag = apps.get_model("news", "Tag")

    for name, description in PRESET_CATEGORIES:
        Category.objects.get_or_create(
            name=name,
            defaults={"description": description},
        )

    for name in PRESET_TAGS:
        Tag.objects.get_or_create(name=name)


def backwards(apps, schema_editor):
    """
    Removes preset categories and tags that have no content
    assigned. Categories or tags in use are left in place.
    """
    Category = apps.get_model("news", "Category")
    Tag = apps.get_model("news", "Tag")

    for name, _ in PRESET_CATEGORIES:
        Category.objects.filter(
            name=name,
            articles__isnull=True,
        ).delete()

    for name in PRESET_TAGS:
        Tag.objects.filter(
            name=name,
            articles__isnull=True,
        ).delete()


class Migration(migrations.Migration):
    """
    Data migration: seeds 8 preset news categories and 15 preset
    tags. Must run after 0002_seed_defaults so the Category and
    Tag tables exist and Uncategorised is already in place.
    """

    dependencies = [
        ("news", "0002_seed_defaults"),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
