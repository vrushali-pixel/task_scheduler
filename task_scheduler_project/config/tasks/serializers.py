from rest_framework import serializers
from django.utils import timezone
from .models import Task, Category


class CategorySerializer(serializers.ModelSerializer):
    def validate_name(self, value):
        # The database also enforces this (uniq_category_name_per_user). Checking here first
        # turns a would-be 500 IntegrityError into a clear 400 message.
        user = self.context['request'].user
        qs = Category.objects.filter(created_by=user, name__iexact=value)
        if self.instance:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise serializers.ValidationError('You already have a category with this name')
        return value

    class Meta:
        model  = Category
        fields = ['id', 'name', 'color']
        read_only_fields = ['id']


class TaskSerializer(serializers.ModelSerializer):
    category_name  = serializers.CharField(source='category.name', read_only=True)
    category_color = serializers.CharField(source='category.color', read_only=True)
    owner_username = serializers.CharField(source='owner.username', read_only=True)

    def validate_category(self, value):
        # Without this check, a user could attach a task to someone else's category just by
        # sending its id (an IDOR bug: Insecure Direct Object Reference).
        if value is not None and value.created_by_id != self.context['request'].user.id:
            raise serializers.ValidationError('Category not found')
        return value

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