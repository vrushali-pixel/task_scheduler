from rest_framework import serializers
from django.utils import timezone
from .models import Task, Category


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = Category
        fields = ['id', 'name', 'color']
        read_only_fields = ['id']


class TaskSerializer(serializers.ModelSerializer):
    category_name  = serializers.CharField(source='category.name', read_only=True)
    category_color = serializers.CharField(source='category.color', read_only=True)
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    def validate_scheduled_time(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError('scheduled_time must be in the future')
        return value

    class Meta:
        model  = Task
        fields = [
            'id', 'title', 'scheduled_time', 'status', 'priority',
            'category', 'category_name', 'category_color',
            'owner', 'owner_username', 'email_notify',
            'retry_count', 'is_completed', 'executed_at', 'created_at',
        ]
        read_only_fields = [
            'status', 'retry_count', 'is_completed',
            'executed_at', 'created_at', 'owner',
            'owner_username', 'category_name', 'category_color',
        ]