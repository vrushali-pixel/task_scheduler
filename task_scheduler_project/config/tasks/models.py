from django.db import models

# Create your models here.


class Task(models.Model):
    title = models.CharField(max_length=255)
    scheduled_time = models.DateTimeField()
    is_completed = models.BooleanField(default=False)
    executed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title
