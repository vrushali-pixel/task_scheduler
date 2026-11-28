from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name       = models.CharField(max_length=100)
    color      = models.CharField(max_length=7, default='#6366f1')  # hex color
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'categories'
        constraints = [
            # Unique per user, not across the whole app: two users can both have "Work".
            models.UniqueConstraint(fields=['created_by', 'name'], name='uniq_category_name_per_user'),
        ]


class Task(models.Model):

    class Status(models.TextChoices):
        PENDING   = 'pending',   'Pending'     # waiting for next_run_at
        QUEUED    = 'queued',    'Queued'      # claimed by the dispatcher, message sent to a worker
        RUNNING   = 'running',   'Running'     # a worker has started it
        COMPLETED = 'completed', 'Completed'
        FAILED    = 'failed',    'Failed'

    class Type(models.TextChoices):
        NOOP    = 'noop',    'No-op (test task)'
        WEBHOOK = 'webhook', 'Call a webhook'

    class Priority(models.TextChoices):
        LOW    = 'low',    'Low'
        MEDIUM = 'medium', 'Medium'
        HIGH   = 'high',   'High'

    # Core
    title          = models.CharField(max_length=255)
    scheduled_time = models.DateTimeField()
    status         = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    is_completed   = models.BooleanField(default=False)
    executed_at    = models.DateTimeField(null=True, blank=True)
    created_at     = models.DateTimeField(auto_now_add=True)
    retry_count    = models.IntegerField(default=0)

    # New fields
    priority       = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    category       = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name='tasks')
    owner          = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tasks')
    email_notify   = models.BooleanField(default=False)  # send email on complete/fail

    # What to run
    task_type      = models.CharField(max_length=20, choices=Type.choices, default=Type.NOOP)
    payload        = models.JSONField(default=dict, blank=True)   # webhook: {"url", "method", "body"}

    # Reliability. The database, not the queue, decides what runs and when.
    max_attempts   = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(1), MaxValueValidator(10)])
    next_run_at    = models.DateTimeField(null=True, blank=True)  # scheduled_time, or later after a failure
    # Lease: if a task is still queued/running after locked_until, its worker is presumed
    # dead and the reaper steps in.
    locked_until   = models.DateTimeField(null=True, blank=True)
    last_error     = models.TextField(blank=True, default='')
    idempotency_key = models.CharField(max_length=100, null=True, blank=True)

    def __str__(self):
        return f'[{self.priority.upper()}] {self.title}'

    class Meta:
        ordering = ['-created_at']
        indexes = [
            # The task list: WHERE owner_id = ? [AND status = ?] ORDER BY created_at DESC
            models.Index(fields=['owner', 'status', '-created_at'], name='task_owner_status_created'),
            # The dispatcher: WHERE status = 'pending' AND next_run_at <= now()
            models.Index(fields=['status', 'next_run_at'], name='task_status_next_run'),
            # The reaper: WHERE status IN ('queued', 'running') AND locked_until < now()
            models.Index(fields=['status', 'locked_until'], name='task_status_locked_until'),
        ]
        constraints = [
            # A retried POST with the same Idempotency-Key must not create a second task.
            models.UniqueConstraint(fields=['owner', 'idempotency_key'], name='uniq_task_idempotency_key',
                                    condition=models.Q(idempotency_key__isnull=False)),
        ]


class TaskRun(models.Model):
    """One attempt at running a task: the audit trail behind status and retry_count."""

    class Outcome(models.TextChoices):
        RUNNING   = 'running',   'Running'
        SUCCEEDED = 'succeeded', 'Succeeded'
        FAILED    = 'failed',    'Failed'
        LOST      = 'lost',      'Lost (worker died, lease expired)'

    task        = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='runs')
    attempt     = models.PositiveSmallIntegerField()
    outcome     = models.CharField(max_length=20, choices=Outcome.choices, default=Outcome.RUNNING)
    worker      = models.CharField(max_length=200, blank=True, default='')
    started_at  = models.DateTimeField()
    finished_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    result      = models.TextField(blank=True, default='')   # short summary, e.g. "HTTP 200"
    error       = models.TextField(blank=True, default='')

    class Meta:
        ordering = ['task', 'attempt']
        constraints = [
            models.UniqueConstraint(fields=['task', 'attempt'], name='uniq_run_attempt'),
        ]