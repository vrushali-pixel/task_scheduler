import logging
from rest_framework.viewsets import ModelViewSet
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from .models import Task
from .serializers import TaskSerializer
from .tasks import execute_task

logger = logging.getLogger(__name__)


class TaskViewSet(ModelViewSet):
    queryset = Task.objects.all().order_by("is_completed","-created_at")
    serializer_class = TaskSerializer

    def create(self, request, *args, **kwargs):
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = serializer.save(is_completed=False)

        if task.scheduled_time > timezone.now():
            execute_task.apply_async(
                args=[task.id],
                eta=task.scheduled_time
            )
            logger.info(
                f"Task {task.id} scheduled for {task.scheduled_time}"
            )

        return Response(
            TaskSerializer(task).data,
            status=status.HTTP_201_CREATED
        )
