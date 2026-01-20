from celery import shared_task
from django.utils import timezone
from django.db import transaction
import logging

from .models import Task

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={"max_retries": 3, "countdown": 5},
)

def execute_task(self, task_id):
    try:
        task = Task.objects.get(id=task_id)

        if task.is_completed:
            logger.info(f"Task {task_id} already completed")
            return

        with transaction.atomic():
            task.is_completed = True
            task.executed_at = timezone.now()
            task.save()

        logger.info(f"Task {task_id} marked as completed")

    except Task.DoesNotExist:
        logger.error(f"Task {task_id} does not exist")

    except Exception as e:
        logger.error(f"Error executing task {task_id}: {str(e)}")
        raise
