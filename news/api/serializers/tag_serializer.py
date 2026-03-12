from rest_framework import serializers
from news.models import Tag


class TagSerializer(serializers.ModelSerializer):
    """
    Serializer for the Tag model.

    Tags are simple — just a name and a timestamp.
    Both list and detail views use this same serializer.
    """

    class Meta:
        model = Tag
        fields = ["id", "name", "created_at"]
        read_only_fields = ["id", "created_at"]
