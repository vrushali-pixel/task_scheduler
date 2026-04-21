import pytest
from django.utils import timezone
from django.contrib.auth.models import User
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tasks.models import Task
from tasks.tasks import execute_task

pytestmark = pytest.mark.django_db


def get_auth_client():
    user = User.objects.create_user(username='testuser', password='testpass123')
    refresh = RefreshToken.for_user(user)
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {str(refresh.access_token)}')
    return client, user


def test_create_task_api():
    client, user = get_auth_client()
    payload = {
        'title': 'Test Task',
        'scheduled_time': (timezone.now() + timezone.timedelta(minutes=5)).isoformat(),
        'priority': 'medium',
    }
    response = client.post('/api/tasks/', payload, format='json')
    assert response.status_code == 201
    assert Task.objects.count() == 1
    task = Task.objects.first()
    assert task.title == 'Test Task'
    assert task.is_completed is False
    assert task.owner == user


def test_execute_task_marks_completed():
    user = User.objects.create_user(username='testuser2', password='testpass123')
    task = Task.objects.create(
        title='Execution Test',
        scheduled_time=timezone.now() + timezone.timedelta(minutes=1),
        is_completed=False,
        owner=user,
        priority='medium',
    )
    execute_task(task.id)
    task.refresh_from_db()
    assert task.is_completed is True
    assert task.executed_at is not None