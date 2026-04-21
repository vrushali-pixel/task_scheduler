import logging
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone

from .models import Task, Category
from .serializers import TaskSerializer, CategorySerializer
from .tasks import execute_task, generate_ai_summary

logger = logging.getLogger(__name__)

PRIORITY_QUEUE = {
    'high':   'high_priority',
    'medium': 'default',
    'low':    'low_priority',
}


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(created_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TaskViewSet(ModelViewSet):
    serializer_class = TaskSerializer

    def get_queryset(self):
        qs = Task.objects.filter(owner=self.request.user)

        # Filter by category
        category = self.request.query_params.get('category')
        if category:
            qs = qs.filter(category__id=category)

        # Filter by priority
        priority = self.request.query_params.get('priority')
        if priority:
            qs = qs.filter(priority=priority)

        # Filter by status
        task_status = self.request.query_params.get('status')
        if task_status:
            qs = qs.filter(status=task_status)

        return qs.order_by('-created_at')

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        task = serializer.save(
            owner=request.user,
            is_completed=False,
            status=Task.Status.PENDING,
        )

        if task.scheduled_time > timezone.now():
            queue = PRIORITY_QUEUE.get(task.priority, 'default')
            execute_task.apply_async(
                args=[task.id],
                eta=task.scheduled_time,
                queue=queue,
            )
            logger.info(f'Task {task.id} [{task.priority}] scheduled on queue={queue}')

        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'], url_path='summary')
    def ai_summary(self, request):
        """Trigger AI summary generation and return result."""
        result = generate_ai_summary(request.user.id)
        return Response(result)

    @action(detail=False, methods=['get'], url_path='stats')
    def stats(self, request):
        """Return task stats for the logged-in user."""
        qs = Task.objects.filter(owner=request.user)
        return Response({
            'total':     qs.count(),
            'pending':   qs.filter(status='pending').count(),
            'running':   qs.filter(status='running').count(),
            'completed': qs.filter(status='completed').count(),
            'failed':    qs.filter(status='failed').count(),
            'high':      qs.filter(priority='high').count(),
            'medium':    qs.filter(priority='medium').count(),
            'low':       qs.filter(priority='low').count(),
        })