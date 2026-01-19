import logging
from celery import shared_task
from django.utils import timezone
from .models import Task

logger = logging.getLogger(__name__)

@shared_task(bind=True, autoretry_for=(Exception,), retry_kwargs={"max_retries": 3, "countdown": 10})
def execute_task(self, task_id):
    logger.info(f"Executing task {task_id}")

    task = Task.objects.get(id=task_id)
    task.is_completed = True
    task.executed_at = timezone.now()
    task.save()

    logger.info(f"Task {task_id} completed successfully")
