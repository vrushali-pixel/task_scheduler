from django.test import TestCase

# Create your tests here.
import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from tasks.models import Task
from tasks.tasks import execute_task


pytestmark = pytest.mark.django_db


def test_create_task_api():
    """
    Test that a task can be created via API
    and is stored correctly in the database.
    """
    client = APIClient()

    payload = {
        "title": "Test Task",
        "scheduled_time": (timezone.now() + timezone.timedelta(minutes=5)).isoformat()
    }

    response = client.post("/api/tasks/", payload, format="json")

    assert response.status_code == 201
    assert Task.objects.count() == 1

    task = Task.objects.first()
    assert task.title == "Test Task"
    assert task.is_completed is False


def test_execute_task_marks_completed():
    """
    Test that executing the Celery task
    marks the task as completed.
    """
    task = Task.objects.create(
        title="Execution Test",
        scheduled_time=timezone.now() + timezone.timedelta(minutes=1),
        is_completed=False
    )

    execute_task(task.id)

    task.refresh_from_db()
    assert task.is_completed is True
    assert task.executed_at is not None
