"""The task engine: which tasks run, who runs them, and what happens when things go wrong.

The life of a task:

    pending --dispatch--> queued --worker claims--> running --> completed
       ^                                               |
       +------- failed attempt, attempts left ---------+--> failed (no attempts left)

Three jobs, each run by Celery (see tasks.py), each safe to run on many machines at once:

1. dispatch_due()  every few seconds: claim due tasks and send each one to a worker.
2. run(task_id)    in a worker: run the task once, record the attempt, decide what is next.
3. reap_expired()  every 30 seconds: tasks whose lease ran out had a worker die under them;
                   put them back so they run again.

Why not Celery's eta=scheduled_time? With Redis as the broker, a message with an eta
more than an hour away (the visibility_timeout) is handed to a second worker and runs
twice; the task also lives only in Redis, so editing or deleting it in the database did
not cancel it. Here the database row is the single source of truth.
"""
import logging
import random
import socket
import time
from datetime import timedelta

from django.db import transaction
from django.db.models import F, Q
from django.utils import timezone

from .handlers import HANDLERS, PermanentError
from .models import Task, TaskRun

logger = logging.getLogger(__name__)

DISPATCH_BATCH = 100
LEASE = timedelta(minutes=5)            # longer than any task may take (webhook timeout is 10 s)
BACKOFF_BASE_SECONDS = 10
BACKOFF_CAP_SECONDS = 3600
WORKER = f'{socket.gethostname()}'


def backoff_seconds(failed_attempts, rng=random.random):
    """Exponential backoff with jitter: about 10 s, 20 s, 40 s, 80 s... capped at 1 hour.

    Doubling gives a struggling service room to recover. The random part (jitter) stops
    a thousand tasks that failed together from all retrying in the same second.
    """
    delay = min(BACKOFF_CAP_SECONDS, BACKOFF_BASE_SECONDS * 2 ** (failed_attempts - 1))
    return delay / 2 + rng() * delay / 2          # somewhere between half and all of it


# --- 1. Dispatch ------------------------------------------------------------------------

def dispatch_due(send, now=None):
    """Claim up to DISPATCH_BATCH due tasks and hand each to send(task). Returns the count.

    SELECT ... FOR UPDATE SKIP LOCKED: each dispatcher locks the rows it takes, and a
    second dispatcher running at the same moment skips those rows instead of waiting for
    them or taking them too. So two dispatchers never send the same task.
    (SQLite has no row locks; Django ignores the clause there. Postgres is the real target.)
    """
    now = now or timezone.now()
    with transaction.atomic():
        due = list(
            Task.objects.select_for_update(skip_locked=True)
            .filter(status=Task.Status.PENDING, next_run_at__lte=now)
            .order_by('next_run_at')[:DISPATCH_BATCH]
        )
        ids = [t.id for t in due]
        Task.objects.filter(id__in=ids).update(status=Task.Status.QUEUED, locked_until=now + LEASE)
    # Send only after the commit: a worker must never receive a task whose row still says pending.
    for t in due:
        t.status = Task.Status.QUEUED
        try:
            send(t)
        except Exception as e:      # broker down: the lease will expire and the reaper retries it
            logger.error('Could not send task %s to the queue: %s', t.id, e)
    return len(due)


# --- 2. Run -----------------------------------------------------------------------------

def run(task_id, now_fn=timezone.now):
    """Run one task once. Safe if the same message arrives twice."""
    started = now_fn()
    # The claim is one conditional UPDATE: "set running WHERE status = queued". The database
    # does it atomically, so if two workers get the same message, exactly one gets 1 row
    # back. The other gets 0 and stops. This is what makes the task idempotent.
    claimed = Task.objects.filter(id=task_id, status=Task.Status.QUEUED).update(
        status=Task.Status.RUNNING, locked_until=started + LEASE,
    )
    if not claimed:
        logger.info('Task %s not claimable (already taken, done or deleted): skipping', task_id)
        return None

    task = Task.objects.get(id=task_id)
    # The attempt number counts every run this task ever had. It is not retry_count, which
    # a manual retry resets to 0 to give the task a fresh set of attempts.
    attempt = _next_attempt(task)
    run_row = TaskRun.objects.create(task=task, attempt=attempt, worker=WORKER, started_at=started)
    _notify(task)

    t0 = time.monotonic()
    try:
        result = HANDLERS[task.task_type](task, attempt, started)
    except Exception as e:  # noqa: BLE001 - every failure is recorded, then classified
        _finish_failure(task, run_row, e, permanent=isinstance(e, PermanentError),
                        duration_ms=int((time.monotonic() - t0) * 1000), now=now_fn())
    else:
        _finish_success(task, run_row, result, int((time.monotonic() - t0) * 1000), now_fn())
    return task


def _finish_success(task, run_row, result, duration_ms, now):
    with transaction.atomic():
        run_row.outcome, run_row.result = TaskRun.Outcome.SUCCEEDED, str(result)[:500]
        run_row.finished_at, run_row.duration_ms = now, duration_ms
        run_row.save()
        Task.objects.filter(id=task.id).update(
            status=Task.Status.COMPLETED, is_completed=True, executed_at=now,
            locked_until=None, last_error='',
        )
    task.refresh_from_db()
    _notify(task, final=True, success=True)


def _finish_failure(task, run_row, error, permanent, duration_ms, now,
                    outcome=TaskRun.Outcome.FAILED):
    message = f'{type(error).__name__}: {error}'[:2000]
    with transaction.atomic():
        run_row.outcome, run_row.error = outcome, message
        run_row.finished_at, run_row.duration_ms = now, duration_ms
        run_row.save()
        failed_attempts = task.retry_count + 1
        give_up = permanent or failed_attempts >= task.max_attempts
        Task.objects.filter(id=task.id).update(
            retry_count=F('retry_count') + 1,
            status=Task.Status.FAILED if give_up else Task.Status.PENDING,
            next_run_at=None if give_up else now + timedelta(seconds=backoff_seconds(failed_attempts)),
            locked_until=None, last_error=message,
        )
    task.refresh_from_db()
    logger.warning('Task %s attempt %s failed (%s): %s', task.id, run_row.attempt,
                   'giving up' if give_up else 'will retry', message)
    _notify(task, final=give_up, success=False)


def _next_attempt(task):
    last = task.runs.order_by('-attempt').values_list('attempt', flat=True).first()
    return (last or 0) + 1


# --- 3. Reap ----------------------------------------------------------------------------

def reap_expired(now=None):
    """Recover tasks whose lease ran out. Returns how many were recovered.

    - queued, lease expired: the message was lost before any worker started it. Nothing
      ran, so it goes back to pending without using up an attempt.
    - running, lease expired: the worker died mid-task. That attempt counts as failed
      ("lost"), and the task retries if it has attempts left.
    """
    now = now or timezone.now()
    with transaction.atomic():
        lost_in_queue = Task.objects.select_for_update(skip_locked=True).filter(
            status=Task.Status.QUEUED, locked_until__lt=now)
        requeued = lost_in_queue.update(status=Task.Status.PENDING, next_run_at=now, locked_until=None)

    recovered = requeued
    stuck = Task.objects.filter(status=Task.Status.RUNNING, locked_until__lt=now)
    for task in stuck:
        # Re-check inside the update so a task that just finished is not touched.
        with transaction.atomic():
            if not Task.objects.select_for_update().filter(
                    Q(id=task.id), Q(status=Task.Status.RUNNING), Q(locked_until__lt=now)).exists():
                continue
            run_row = (TaskRun.objects.filter(task=task, outcome=TaskRun.Outcome.RUNNING)
                       .order_by('-attempt').first())
            if run_row is None:     # it died before even recording the attempt
                run_row = TaskRun.objects.create(task=task, attempt=_next_attempt(task), started_at=now)
        _finish_failure(task, run_row, TimeoutError('lease expired: worker died or hung'), permanent=False,
                        duration_ms=None, now=now, outcome=TaskRun.Outcome.LOST)
        recovered += 1
    if recovered:
        logger.warning('Reaper recovered %s task(s)', recovered)
    return recovered


# --- Notifications (WebSocket + email); failures here never break a task ---------------

def _notify(task, final=False, success=False):
    from .tasks import broadcast_task, send_task_email
    broadcast_task(task)
    if final:
        send_task_email(task, success=success)
