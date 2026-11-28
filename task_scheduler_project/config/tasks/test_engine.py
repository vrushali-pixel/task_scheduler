"""Tests for the task engine: dispatch, idempotent claims, retries, crash recovery, webhooks.

These are the failure stories an interviewer asks about ("what if a worker crashes?",
"what if the message arrives twice?"), each shown as a test.
"""
import hashlib
import hmac
from datetime import timedelta

import pytest
import requests
from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from tasks import engine, handlers
from tasks.models import Task, TaskRun

pytestmark = pytest.mark.django_db


@pytest.fixture
def user():
    return User.objects.create_user(username='alice', password='x')


@pytest.fixture
def public_dns(monkeypatch):
    """Pretend every host name resolves to a public address (tests run offline)."""
    monkeypatch.setattr(handlers, 'resolve_host', lambda host: {'93.184.216.34'})


def make_task(user, minutes_from_now=-1, **kw):
    when = timezone.now() + timedelta(minutes=minutes_from_now)
    return Task.objects.create(title='t', scheduled_time=when, next_run_at=when, owner=user, **kw)


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


def fake_http(monkeypatch, *statuses_or_errors):
    """Each call to requests.request returns (or raises) the next item. Records every call."""
    calls, items = [], list(statuses_or_errors)

    def request(method, url, **kw):
        calls.append({'method': method, 'url': url, **kw})
        item = items.pop(0)
        if isinstance(item, Exception):
            raise item
        return FakeResponse(item)
    monkeypatch.setattr(handlers.requests, 'request', request)
    return calls


def run_everything_due(now=None):
    """Dispatcher + worker in one go, as Celery would do it."""
    return engine.dispatch_due(send=lambda t: engine.run(t.id), now=now)


# --- Dispatch ---------------------------------------------------------------------------

def test_only_due_tasks_are_dispatched(user):
    due = make_task(user, minutes_from_now=-1)
    later = make_task(user, minutes_from_now=60)
    sent = []

    assert engine.dispatch_due(send=sent.append) == 1

    assert [t.id for t in sent] == [due.id]
    due.refresh_from_db(), later.refresh_from_db()
    assert due.status == 'queued' and due.locked_until is not None
    assert later.status == 'pending'


def test_a_task_is_dispatched_once_even_if_the_dispatcher_runs_again(user):
    make_task(user)
    sent = []
    engine.dispatch_due(send=sent.append)
    engine.dispatch_due(send=sent.append)
    assert len(sent) == 1


def test_broker_down_leaves_the_task_for_the_reaper(user):
    task = make_task(user)

    def broken_send(t):
        raise ConnectionError('redis down')
    engine.dispatch_due(send=broken_send)

    task.refresh_from_db()
    assert task.status == 'queued'                      # claimed, but no worker got it
    engine.reap_expired(now=timezone.now() + engine.LEASE + timedelta(seconds=1))
    task.refresh_from_db()
    assert task.status == 'pending' and task.retry_count == 0   # back in line, no attempt used up


# --- Idempotent claim -------------------------------------------------------------------

def test_duplicate_message_runs_the_task_only_once(user):
    task = make_task(user)
    engine.dispatch_due(send=lambda t: None)

    engine.run(task.id)
    engine.run(task.id)                                 # the same message delivered again

    assert TaskRun.objects.filter(task=task).count() == 1
    task.refresh_from_db()
    assert task.status == 'completed'


def test_deleted_task_is_skipped_by_the_worker(user):
    task = make_task(user)
    engine.dispatch_due(send=lambda t: None)
    Task.objects.filter(id=task.id).delete()
    assert engine.run(task.id) is None


# --- Retries and backoff ----------------------------------------------------------------

def test_backoff_doubles_and_is_capped():
    no_jitter = lambda: 1.0                     # noqa: E731 - upper end of the random range
    assert [engine.backoff_seconds(n, rng=no_jitter) for n in (1, 2, 3, 4)] == [10, 20, 40, 80]
    assert engine.backoff_seconds(30, rng=no_jitter) == engine.BACKOFF_CAP_SECONDS
    assert engine.backoff_seconds(3, rng=lambda: 0.0) == 20          # jitter: never below half


def test_retryable_failure_retries_later_then_succeeds(user, monkeypatch, public_dns):
    calls = fake_http(monkeypatch, 503, 200)
    task = make_task(user, task_type='webhook', payload={'url': 'https://hooks.example.com/x'})

    run_everything_due()
    task.refresh_from_db()
    assert task.status == 'pending' and task.retry_count == 1
    assert task.next_run_at > timezone.now()            # backoff: not straight away
    assert 'HTTP 503' in task.last_error

    run_everything_due(now=task.next_run_at)
    task.refresh_from_db()
    assert task.status == 'completed'
    assert [r.outcome for r in task.runs.all()] == ['failed', 'succeeded']
    assert len(calls) == 2


def test_gives_up_after_max_attempts(user, monkeypatch, public_dns):
    fake_http(monkeypatch, requests.Timeout('slow'), requests.Timeout('slow'))
    task = make_task(user, task_type='webhook', payload={'url': 'https://hooks.example.com/x'}, max_attempts=2)

    run_everything_due()
    task.refresh_from_db()
    run_everything_due(now=task.next_run_at)
    task.refresh_from_db()

    assert task.status == 'failed'
    assert task.retry_count == 2
    assert task.next_run_at is None


def test_permanent_failure_does_not_retry(user, monkeypatch, public_dns):
    fake_http(monkeypatch, 404)
    task = make_task(user, task_type='webhook', payload={'url': 'https://hooks.example.com/x'})
    run_everything_due()
    task.refresh_from_db()
    assert task.status == 'failed' and task.retry_count == 1      # one try only: a 404 will not fix itself


# --- Crash recovery (the reaper) --------------------------------------------------------

def test_worker_crash_mid_task_is_recovered_and_counted(user):
    task = make_task(user)
    engine.dispatch_due(send=lambda t: None)
    # A worker claims it and starts, then dies before finishing: simulate the half-done state.
    Task.objects.filter(id=task.id).update(status='running', locked_until=timezone.now() + engine.LEASE)
    TaskRun.objects.create(task=task, attempt=1, started_at=timezone.now())

    assert engine.reap_expired() == 0                   # lease not over yet: leave it alone
    assert engine.reap_expired(now=timezone.now() + engine.LEASE + timedelta(seconds=1)) == 1

    task.refresh_from_db()
    assert task.status == 'pending' and task.retry_count == 1
    assert task.runs.get(attempt=1).outcome == 'lost'


# --- Webhooks: signing and SSRF ---------------------------------------------------------

def test_webhook_is_signed_and_carries_an_idempotency_key(user, monkeypatch, public_dns, settings):
    settings.WEBHOOK_SIGNING_SECRET = 'shh'
    calls = fake_http(monkeypatch, 200)
    task = make_task(user, task_type='webhook',
                     payload={'url': 'https://hooks.example.com/x', 'body': {'hello': 'world'}})
    run_everything_due()

    sent = calls[0]
    headers = sent['headers']
    expected = hmac.new(b'shh', f"{headers['X-Timestamp']}.".encode() + sent['data'], hashlib.sha256).hexdigest()
    assert headers['X-Signature'] == f'sha256={expected}'     # what a receiver would check
    assert headers['Idempotency-Key'] == f'task-{task.id}'
    assert sent['allow_redirects'] is False
    assert sent['timeout'] == handlers.WEBHOOK_TIMEOUT_SECONDS


@pytest.mark.parametrize('address', ['127.0.0.1', '10.0.0.5', '192.168.1.1', '169.254.169.254', '::1'])
def test_ssrf_guard_blocks_internal_addresses(address, monkeypatch):
    monkeypatch.setattr(handlers, 'resolve_host', lambda host: {address})
    with pytest.raises(handlers.PermanentError, match='Blocked address'):
        handlers.check_url_is_public('http://innocent-looking.example.com/')


def test_api_rejects_a_webhook_to_an_internal_address(user, monkeypatch):
    monkeypatch.setattr(handlers, 'resolve_host', lambda host: {'127.0.0.1'})
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    r = client.post('/api/tasks/', {
        'title': 'steal redis', 'task_type': 'webhook', 'payload': {'url': 'http://localhost:6379/'},
        'scheduled_time': (timezone.now() + timedelta(minutes=5)).isoformat(),
    }, format='json')
    assert r.status_code == 400
    assert 'Blocked address' in str(r.data['payload'])


# --- API: idempotent POST, edit, retry, run history -------------------------------------

@pytest.fixture
def api(user):
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION=f'Bearer {RefreshToken.for_user(user).access_token}')
    return client


def new_task_body(**kw):
    return {'title': 'report', 'scheduled_time': (timezone.now() + timedelta(minutes=5)).isoformat(), **kw}


def test_same_idempotency_key_returns_the_same_task(api):
    first = api.post('/api/tasks/', new_task_body(), format='json', HTTP_IDEMPOTENCY_KEY='abc-123')
    again = api.post('/api/tasks/', new_task_body(), format='json', HTTP_IDEMPOTENCY_KEY='abc-123')
    assert first.status_code == 201 and again.status_code == 200
    assert first.data['id'] == again.data['id']
    assert Task.objects.count() == 1


def test_editing_scheduled_time_moves_the_next_run(api):
    task_id = api.post('/api/tasks/', new_task_body(), format='json').data['id']
    later = (timezone.now() + timedelta(days=1)).isoformat()
    r = api.patch(f'/api/tasks/{task_id}/', {'scheduled_time': later}, format='json')
    assert r.status_code == 200
    task = Task.objects.get(id=task_id)
    assert task.next_run_at == task.scheduled_time


def test_cannot_edit_a_task_that_already_ran(api, user):
    task = make_task(user)
    run_everything_due()
    r = api.patch(f'/api/tasks/{task.id}/', {'title': 'new'}, format='json')
    assert r.status_code == 400


def test_retry_a_failed_task_and_see_its_runs(api, user, monkeypatch, public_dns):
    fake_http(monkeypatch, 404, 200)
    task = make_task(user, task_type='webhook', payload={'url': 'https://hooks.example.com/x'})
    run_everything_due()

    assert api.post(f'/api/tasks/{task.id}/retry/').status_code == 200
    run_everything_due()
    runs = api.get(f'/api/tasks/{task.id}/runs/').data

    assert [r['outcome'] for r in runs] == ['failed', 'succeeded']
    assert api.post(f'/api/tasks/{task.id}/retry/').status_code == 409      # completed: nothing to retry
