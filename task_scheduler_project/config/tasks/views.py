import logging
from rest_framework.viewsets import ModelViewSet
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from rest_framework.pagination import CursorPagination
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.db.models import Count, Q

from .models import Task, Category
from .serializers import TaskSerializer, CategorySerializer, TaskRunSerializer
from .tasks import generate_ai_summary

logger = logging.getLogger(__name__)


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
        """Create a task. Nothing is sent to Celery here: the dispatcher picks the task up when
        next_run_at arrives, so an edit or delete before then simply takes effect.

        Idempotency-Key header: a client that retries a POST after a timeout (it cannot know
        whether the first one arrived) sends the same key, and gets the same task back
        instead of creating a duplicate.
        """
        key = request.headers.get('Idempotency-Key') or None
        if key:
            existing = Task.objects.filter(owner=request.user, idempotency_key=key).first()
            if existing:
                return Response(TaskSerializer(existing, context={'request': request}).data,
                                status=status.HTTP_200_OK)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                task = serializer.save(
                    owner=request.user, is_completed=False, status=Task.Status.PENDING,
                    next_run_at=serializer.validated_data['scheduled_time'], idempotency_key=key,
                )
        except IntegrityError:
            # Two requests with the same key arrived at the same moment; the unique constraint
            # let only one insert win. Return the winner.
            task = Task.objects.get(owner=request.user, idempotency_key=key)
            return Response(TaskSerializer(task, context={'request': request}).data, status=status.HTTP_200_OK)

        logger.info('Task %s [%s/%s] created, runs at %s', task.id, task.task_type, task.priority, task.next_run_at)
        return Response(TaskSerializer(task, context={'request': request}).data, status=status.HTTP_201_CREATED)

    def perform_update(self, serializer):
        task = serializer.instance
        if task.status != Task.Status.PENDING:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'status': f'Only pending tasks can be edited (this one is {task.status})'})
        task = serializer.save()
        # Moving scheduled_time moves the next run too: the row is the schedule.
        Task.objects.filter(id=task.id).update(next_run_at=task.scheduled_time)

    @action(detail=True, methods=['post'], url_path='retry')
    def retry(self, request, pk=None):
        """Run a failed task again now, with a fresh set of attempts."""
        task = self.get_object()
        updated = Task.objects.filter(id=task.id, status=Task.Status.FAILED).update(
            status=Task.Status.PENDING, next_run_at=timezone.now(), retry_count=0, last_error='',
        )
        if not updated:
            return Response({'detail': f'Only failed tasks can be retried (this one is {task.status})'},
                            status=status.HTTP_409_CONFLICT)
        task.refresh_from_db()
        return Response(TaskSerializer(task, context={'request': request}).data)

    @action(detail=True, methods=['get'], url_path='runs')
    def runs(self, request, pk=None):
        """Every attempt at this task: when, where, how long, and what went wrong."""
        task = self.get_object()
        return Response(TaskRunSerializer(task.runs.all(), many=True).data)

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
            queued=Count('id', filter=Q(status=S.QUEUED)),
            running=Count('id', filter=Q(status=S.RUNNING)),
            completed=Count('id', filter=Q(status=S.COMPLETED)),
            failed=Count('id', filter=Q(status=S.FAILED)),
            high=Count('id', filter=Q(priority=P.HIGH)),
            medium=Count('id', filter=Q(priority=P.MEDIUM)),
            low=Count('id', filter=Q(priority=P.LOW)),
        )
        return Response(counts)