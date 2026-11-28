"""API tests for security, correctness and query counts.

Each test names the interview concept it proves, so it can be shown in a deep-dive.
"""
import pytest
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tasks.models import Category, Task

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def no_broker(monkeypatch):
    """Tests must not need Redis: record what would be queued instead of sending it."""
    queued = []
    monkeypatch.setattr('tasks.views.execute_task.apply_async', lambda *a, **kw: queued.append(kw))
    return queued


def client_for(username):
    user = User.objects.create_user(username=username, password='testpass123')
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return client, user


def future(minutes=10):
    return (timezone.now() + timezone.timedelta(minutes=minutes)).isoformat()


def make_tasks(user, n, category=None):
    when = timezone.now() + timezone.timedelta(hours=1)
    Task.objects.bulk_create(
        Task(title=f'Task {i}', scheduled_time=when, owner=user, category=category) for i in range(n)
    )


# --- Auth and isolation ---------------------------------------------------------------

def test_requests_without_token_are_rejected():
    assert APIClient().get('/api/tasks/').status_code == 401


def test_users_cannot_see_or_delete_each_others_tasks():
    alice, alice_user = client_for('alice')
    bob, _ = client_for('bob')
    make_tasks(alice_user, 1)
    task = Task.objects.get()

    assert bob.get('/api/tasks/').data['results'] == []
    assert bob.get(f'/api/tasks/{task.id}/').status_code == 404      # 404, not 403: don't reveal it exists
    assert bob.delete(f'/api/tasks/{task.id}/').status_code == 404
    assert Task.objects.filter(id=task.id).exists()


def test_cannot_attach_a_task_to_someone_elses_category():
    """IDOR: sending another user's category id must not work."""
    alice, alice_user = client_for('alice')
    bob, _ = client_for('bob')
    alices_category = Category.objects.create(name='Work', created_by=alice_user)

    r = bob.post('/api/tasks/', {'title': 'x', 'scheduled_time': future(), 'category': alices_category.id},
                 format='json')

    assert r.status_code == 400
    assert 'category' in r.data
    assert Task.objects.count() == 0


# --- Validation ------------------------------------------------------------------------

def test_scheduled_time_in_the_past_is_a_400():
    client, _ = client_for('alice')
    past = (timezone.now() - timezone.timedelta(minutes=1)).isoformat()
    r = client.post('/api/tasks/', {'title': 'late', 'scheduled_time': past}, format='json')
    assert r.status_code == 400
    assert 'scheduled_time' in r.data


def test_category_names_are_unique_per_user_not_globally():
    alice, _ = client_for('alice')
    bob, _ = client_for('bob')

    assert alice.post('/api/categories/', {'name': 'Work'}, format='json').status_code == 201
    dup = alice.post('/api/categories/', {'name': 'work'}, format='json')
    assert dup.status_code == 400                                   # a clear 400, not a 500 IntegrityError
    assert bob.post('/api/categories/', {'name': 'Work'}, format='json').status_code == 201


def test_creating_a_task_queues_it_on_its_priority_queue(no_broker):
    client, _ = client_for('alice')
    r = client.post('/api/tasks/', {'title': 'urgent', 'scheduled_time': future(), 'priority': 'high'},
                    format='json')
    assert r.status_code == 201
    assert r.data['status'] == 'pending'
    assert no_broker[0]['queue'] == 'high_priority'


# --- Performance: query counts --------------------------------------------------------

def test_task_list_query_count_does_not_grow_with_rows(django_assert_max_num_queries):
    """N+1 check: 60 tasks with categories still cost a fixed number of queries."""
    client, user = client_for('alice')
    make_tasks(user, 60, category=Category.objects.create(name='Work', created_by=user))

    with django_assert_max_num_queries(3):      # user lookup for the token + the task page
        r = client.get('/api/tasks/')
    assert r.status_code == 200
    assert len(r.data['results']) == 50
    assert r.data['results'][0]['category_name'] == 'Work'


def test_cursor_pagination_walks_every_task_once():
    client, user = client_for('alice')
    make_tasks(user, 120)

    seen, url = [], '/api/tasks/?page_size=50'
    while url:
        page = client.get(url).data
        seen += [t['id'] for t in page['results']]
        url = page['next']
    assert len(seen) == 120
    assert len(set(seen)) == 120                # no duplicates, nothing skipped


def test_stats_are_right_and_take_one_query(django_assert_max_num_queries):
    client, user = client_for('alice')
    make_tasks(user, 3)
    Task.objects.filter(id=Task.objects.first().id).update(status='failed', priority='high')

    with django_assert_max_num_queries(2):      # user lookup + one aggregate
        r = client.get('/api/tasks/stats/')
    assert r.data['total'] == 3
    assert r.data['pending'] == 2
    assert r.data['failed'] == 1
    assert r.data['high'] == 1
    assert r.data['medium'] == 2
