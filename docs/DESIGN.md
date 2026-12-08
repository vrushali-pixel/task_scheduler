# Task Scheduler: how it works and why

A REST API for scheduling work to run later: call a webhook at 9:00, retry it if the
receiver is down, and never run it twice by accident. Django + DRF, Celery workers,
Redis as the message broker, PostgreSQL as the source of truth, React dashboard with
live updates over WebSockets.

## The life of a task

```
pending --dispatcher--> queued --worker claims--> running --> completed
   ^                                                 |
   +---------- failed, attempts left (backoff) ------+--> failed (no attempts left)
```

| Piece | Runs | Does |
|---|---|---|
| API (`views.py`) | per request | Saves the task row with `next_run_at = scheduled_time`. Sends nothing to Celery. |
| Dispatcher (`engine.dispatch_due`) | Celery Beat, every 5 s | Claims up to 100 due tasks with `SELECT … FOR UPDATE SKIP LOCKED`, marks them `queued` with a 5-minute lease, sends each to its priority queue. |
| Worker (`engine.run`) | Celery worker | Claims `queued → running` with one conditional `UPDATE`, runs the handler, records a `TaskRun`, then completes, schedules a retry, or fails. |
| Reaper (`engine.reap_expired`) | Celery Beat, every 30 s | Finds tasks whose lease ran out (the worker died) and puts them back. |

## Questions this design answers

**Why not `apply_async(eta=scheduled_time)`?** That was the first version. With Redis, a
message whose eta is more than the `visibility_timeout` (1 hour by default) away is handed
to another worker and runs twice. The task also existed only in Redis, so editing or
deleting it in the database did not cancel the run. Now the row is the schedule: edit
`scheduled_time` and `next_run_at` moves with it; delete the row and nothing runs.

**What if two dispatchers run at once?** `SKIP LOCKED`: each one locks the rows it takes,
and the other skips locked rows instead of waiting or taking them too.

**What if the same message reaches a worker twice?** The claim is
`UPDATE … SET status='running' WHERE id=? AND status='queued'`. The database does that
atomically, so exactly one worker gets "1 row updated". The other gets 0 and stops.
Test: `test_duplicate_message_runs_the_task_only_once`.

**What if a worker crashes mid-task?** Its lease (`locked_until`) runs out, and the reaper
records the attempt as `lost` and schedules a retry. If the task was only `queued` (the message
was lost before anyone started it), it goes back to `pending` without using up an attempt.
Celery runs with `acks_late`, so Redis keeps a message until its task finishes.

**So is it exactly-once?** No: no system can promise exactly-once *side effects*. If a worker
sends the webhook and then dies before saving, the webhook is sent again. That is
**at-least-once delivery**, made safe by an **idempotency key**: every call carries
`Idempotency-Key: task-<id>`, and the receiver ignores a key it has already seen.

**How do retries work?** Retries are rows in the database, not Celery's in-memory
retry, so they survive restarts. The wait doubles each time (about 10 s, 20 s, 40 s…, up to 1 hour)
with random jitter, so a thousand tasks that failed together don't all retry in the same
second. Timeouts, 5xx, 408 and 429 are retried. Other 4xx errors and blocked URLs fail at
once, because trying again won't help. Every attempt is in `TaskRun`, shown at
`GET /api/tasks/{id}/runs/`.

**Can a client create a duplicate by retrying a POST?** Not with an `Idempotency-Key`
header: the same key returns the same task (200). Two requests arriving at the same moment
are settled by a partial unique constraint on `(owner, idempotency_key)`.

**Isn't calling user-supplied URLs dangerous?** Yes: that's SSRF. A user could point a
webhook at `http://localhost:6379` (our Redis) or `169.254.169.254` (cloud credentials).
The host must resolve only to public IPs. It is checked at create time and again at run
time, because DNS can change in between. Redirects are not followed.
Remaining gap: DNS rebinding between the check and the connect. The full fix is connecting
to the checked IP itself, or an egress proxy.

**How does the receiver know the call is real?** HMAC-SHA256 of `timestamp.body` with a
shared secret, in `X-Signature`, the same scheme Stripe and GitHub use. The timestamp
lets the receiver reject replays of old calls.

## Data and queries

- Indexes match the queries: `(owner, status, -created_at)` for the task list,
  `(status, next_run_at)` for the dispatcher, `(status, locked_until)` for the reaper.
- The task list uses `select_related('category', 'owner')`: 1 query instead of 1 + 2N (N+1).
- Stats come from one aggregate with `COUNT(*) FILTER (WHERE …)` instead of 8 queries.
- Cursor pagination (50 per page): no `OFFSET` scans, and no rows shifting between pages
  while new tasks arrive.
- Security: every query is scoped to `request.user` (another user's task is a 404). A task
  can only use the owner's own categories (IDOR fix). Category names are unique per user.

## Running it

```
cd task_scheduler_project/config
docker compose up            # Postgres, Redis, API, worker, beat, Flower, frontend
pytest -q                    # 32 tests; no Redis needed
```
