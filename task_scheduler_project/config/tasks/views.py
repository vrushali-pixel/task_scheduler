import logging
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import CursorPagination
from django.db.models import Count, Q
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


class TaskCursorPagination(CursorPagination):
    """Cursor pagination: the next page starts after the last row seen, not at an offset.

    OFFSET 10000 makes the database read and throw away 10,000 rows; a cursor uses the
    index to jump straight there, and new tasks arriving never shift rows between pages.
    """
    page_size = 50
    max_page_size = 200
    page_size_query_param = 'page_size'
    ordering = ('-created_at', '-id')   # id breaks ties so the order is always the same


class CategoryViewSet(ModelViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        return Category.objects.filter(created_by=self.request.user)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TaskViewSet(ModelViewSet):
    serializer_class = TaskSerializer
    pagination_class = TaskCursorPagination

    def get_queryset(self):
        # select_related: the serializer shows category.name and owner.username. Without it,
        # 50 tasks = 1 query for the tasks + 50 for categories + 50 for owners (the N+1 problem).
        # With it, one query with JOINs.
        qs = Task.objects.filter(owner=self.request.user).select_related('category', 'owner')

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
        # One query with conditional counts (COUNT(*) FILTER (WHERE ...)) instead of 8 queries.
        S, P = Task.Status, Task.Priority
        counts = Task.objects.filter(owner=request.user).aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status=S.PENDING)),
            running=Count('id', filter=Q(status=S.RUNNING)),
            completed=Count('id', filter=Q(status=S.COMPLETED)),
            failed=Count('id', filter=Q(status=S.FAILED)),
            high=Count('id', filter=Q(priority=P.HIGH)),
            medium=Count('id', filter=Q(priority=P.MEDIUM)),
            low=Count('id', filter=Q(priority=P.LOW)),
        )
        return Response(counts)