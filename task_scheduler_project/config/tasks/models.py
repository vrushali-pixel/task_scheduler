from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    name       = models.CharField(max_length=100, unique=True)
    color      = models.CharField(max_length=7, default='#6366f1')  # hex color
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = 'categories'


class Task(models.Model):

    class Status(models.TextChoices):
        PENDING   = 'pending',   'Pending'
        RUNNING   = 'running',   'Running'
        COMPLETED = 'completed', 'Completed'
        FAILED    = 'failed',    'Failed'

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

    def __str__(self):
        return f'[{self.priority.upper()}] {self.title}'

    class Meta:
        ordering = ['-created_at']