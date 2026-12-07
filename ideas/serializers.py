from rest_framework import serializers

from categories.models import Category
from ideas.models import Idea


class IdeaSerializer(serializers.ModelSerializer):

    category = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Category.objects.all(),
        required=False,
        write_only=True,
    )
    category_names = serializers.StringRelatedField(
        many=True,
        source='category',
        read_only=True,
    )

    class Meta:
        model = Idea
        fields = ['id', 'title', 'description', 'category', 'category_names', 'inspiration_coins', 'status']
        read_only_fields = ['id', 'inspiration_coins', 'status']
