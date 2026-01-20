from rest_framework import serializers
from django.utils import timezone
from .models import Task

class TaskSerializer(serializers.ModelSerializer):
    def validate_scheduled_time(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError(
                "scheduled_time must be in the future"
            )
        return value

    class Meta:
        model = Task
        fields = "__all__"
