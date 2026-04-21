from celery import shared_task
from django.utils import timezone
from django.db import transaction
from django.core.mail import send_mail
from django.conf import settings
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import logging

from .models import Task

logger = logging.getLogger(__name__)

PRIORITY_QUEUE = {
    'high':   'high_priority',
    'medium': 'default',
    'low':    'low_priority',
}


def broadcast_task(task):
    try:
        from .serializers import TaskSerializer
        channel_layer = get_channel_layer()
        async_to_sync(channel_layer.group_send)(
            f'tasks_{task.owner_id}',
            {
                'type':    'task_update',
                'payload': TaskSerializer(task).data,
            }
        )
    except Exception as e:
        logger.warning(f'WebSocket broadcast failed for task {task.id}: {e}')


def send_task_email(task, success=True):
    if not task.email_notify:
        return
    email = task.owner.email
    if not email:
        return
    subject = f'Task {"Completed" if success else "Failed"}: {task.title}'
    message = (
        f'Your task "{task.title}" has {"completed successfully" if success else "failed"}.\n\n'
        f'Priority: {task.priority.upper()}\n'
        f'Scheduled: {task.scheduled_time}\n'
        f'Executed: {task.executed_at}\n'
        f'Retries: {task.retry_count}\n'
    )
    try:
        send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [email], fail_silently=True)
    except Exception as e:
        logger.error(f'Email failed for task {task.id}: {e}')


@shared_task(
    bind=True,
    autoretry_for=(Exception,),
    retry_kwargs={'max_retries': 3, 'countdown': 5},
)
def execute_task(self, task_id):
    try:
        task = Task.objects.get(id=task_id)

        if task.status == Task.Status.COMPLETED:
            return

        with transaction.atomic():
            task.status = Task.Status.RUNNING
            task.save(update_fields=['status'])
        broadcast_task(task)

        with transaction.atomic():
            task.status = Task.Status.COMPLETED
            task.is_completed = True
            task.executed_at = timezone.now()
            task.save(update_fields=['status', 'is_completed', 'executed_at'])
        broadcast_task(task)

        send_task_email(task, success=True)
        logger.info(f'Task {task_id} completed successfully')

    except Task.DoesNotExist:
        logger.error(f'Task {task_id} does not exist')

    except Exception as e:
        logger.error(f'Task {task_id} failed: {e}')
        try:
            task.retry_count = self.request.retries + 1
            if self.request.retries >= self.max_retries:
                task.status = Task.Status.FAILED
                task.save(update_fields=['status', 'retry_count'])
                broadcast_task(task)
                send_task_email(task, success=False)
            else:
                task.save(update_fields=['retry_count'])
        except Exception:
            pass
        raise


@shared_task
def generate_ai_summary(user_id):
    import requests
    from django.contrib.auth.models import User
    try:
        user = User.objects.get(id=user_id)
        tasks = Task.objects.filter(owner=user).order_by('-created_at')[:50]
        if not tasks:
            return {'summary': 'No tasks found.'}
        task_data = '\n'.join([
            f'- [{t.priority.upper()}] {t.title} | status={t.status} | '
            f'retries={t.retry_count} | category={t.category.name if t.category else "none"}'
            for t in tasks
        ])
        prompt = f"""Analyze these tasks for user "{user.username}" and provide:
1. Overall productivity summary (2-3 sentences)
2. Most common failure reasons if any
3. Priority distribution insights
4. One actionable recommendation

Tasks:
{task_data}"""
        response = requests.post(
            'https://api.groq.com/openai/v1/chat/completions',
            headers={'Authorization': f'Bearer {settings.GROQ_API_KEY}', 'Content-Type': 'application/json'},
            json={'model': 'llama-3.3-70b-versatile', 'messages': [{'role': 'user', 'content': prompt}], 'max_tokens': 500},
            timeout=30,
        )
        response.raise_for_status()
        return {'summary': response.json()['choices'][0]['message']['content']}
    except Exception as e:
        logger.error(f'AI summary failed: {e}')
        return {'summary': 'Unable to generate summary at this time.'}