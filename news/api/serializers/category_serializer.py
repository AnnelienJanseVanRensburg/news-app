from rest_framework import serializers
from news.models import Category


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer for the Category model.

    Used for both reading (list/retrieve) and writing
    (create/update) category data. The id and created_at
    fields are read-only — they are included in responses
    but ignored in incoming request data.
    """

    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at"]
        read_only_fields = ["id", "created_at"]
