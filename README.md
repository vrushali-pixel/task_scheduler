# Task Scheduler API

A backend service built with **Django**, **Django REST Framework**, **PostgreSQL**, **Celery**, and **Redis** that allows users to create tasks scheduled for future execution.  
Tasks are executed asynchronously and automatically marked as completed once processed.

This project was developed as part of a backend assignment to demonstrate **API design, background processing, scheduling, throttling, and reliability**.

---

## Features

- Create tasks with a scheduled execution time
- Asynchronous task execution using Celery
- Redis as message broker and result backend
- PostgreSQL for persistent task storage
- Task execution status tracking
- API rate limiting (throttling)
- Logging for task execution lifecycle
- Timezone-aware scheduling (UTC)

---

## Tech Stack

- **Backend:** Django, Django REST Framework  
- **Database:** PostgreSQL  
- **Async Processing:** Celery  
- **Message Broker:** Redis  
- **Testing:** Pytest, pytest-django  

---

## System Architecture

# Task Scheduler API

A backend service built with **Django**, **Django REST Framework**, **PostgreSQL**, **Celery**, and **Redis** that allows users to create tasks scheduled for future execution.  
Tasks are executed asynchronously and automatically marked as completed once processed.

This project was developed as part of a backend assignment to demonstrate **API design, background processing, scheduling, throttling, and reliability**.

---

## Features

- Create tasks with a scheduled execution time
- Asynchronous task execution using Celery
- Redis as message broker and result backend
- PostgreSQL for persistent task storage
- Task execution status tracking
- API rate limiting (throttling)
- Logging for task execution lifecycle
- Timezone-aware scheduling (UTC)

---

## Tech Stack

- **Backend:** Django, Django REST Framework  
- **Database:** PostgreSQL  
- **Async Processing:** Celery  
- **Message Broker:** Redis  
- **Testing:** Pytest, pytest-django  

---

## System Architecture

Client
|
v
Django REST API
|
v
PostgreSQL (task metadata)
|
v
Celery Worker
|
v
Redis (broker & backend)



### Execution Flow
1. A task is created via the REST API.
2. Task metadata is stored in PostgreSQL.
3. The task is scheduled using Celery with an ETA.
4. Redis queues the task.
5. Celery worker executes the task at the scheduled time.
6. The task is marked as completed in the database.

---

## API Endpoints

### Create Task
`POST /api/tasks/`

**Request Body**
```json
{
  "name": "Sample Task",
  "scheduled_time": "2026-01-21T11:30:00Z"
}

{
  "id": 25,
  "name": "Sample Task",
  "scheduled_time": "2026-01-21T11:30:00Z",
  "is_completed": false,
  "executed_at": null
}

List Tasks

GET /api/tasks/

Returns all tasks along with their execution status.

Retrieve Single Task

GET /api/tasks/{id}/

Task Scheduling Logic

Tasks are scheduled using Celery’s eta parameter.

When the scheduled time is reached:

Celery executes the task.

is_completed is set to true.

executed_at is populated with the execution timestamp.

Important:
A task will remain incomplete until the scheduled time is reached and the worker executes it.

Timezone Handling

Django is configured with USE_TZ = True.

All timestamps are handled in UTC.

API clients must send scheduled_time in ISO-8601 UTC format.

Example:

2026-01-21T11:30:00Z


This avoids timezone ambiguity and ensures consistent scheduling.

Rate Limiting / Throttling

API endpoints are rate-limited.

Excessive requests result in:

HTTP 429 Too Many Requests


This behavior is demonstrated in the demo video.

Testing

Tests are written using pytest and pytest-django.

Run tests:

pytest

Local Setup
1. Clone the Repository
git clone <repository-url>
cd task_scheduler_project

2. Create and Activate Virtual Environment
python -m venv venv
venv\Scripts\activate   # Windows

3. Install Dependencies
pip install -r requirements.txt

4. Start Required Services

Ensure:

PostgreSQL is running

Redis is running on localhost:6379

5. Run Migrations
python manage.py migrate

6. Start Django Server
python manage.py runserver

7. Start Celery Worker (separate terminal)
celery -A config worker -l info

Demo Video

Demo Video Link:
👉 (Add your video link here)

The demo shows:

Django server, Redis, and Celery running

Task creation and scheduling

Task completion after scheduled time

API throttling (429 responses)

AI Usage Disclosure

AI tools were used for:

Documentation assistance

Debugging guidance

All core logic, architecture decisions, and final implementation were done manually.

See AI_usage.md for details.

Optional Features Not Implemented

Authentication (JWT / sessions)

Docker / docker-compose

Metrics dashboards

Cloud deployment

These were optional per assignment requirements.

Project Status

Core requirements implemented

Background execution verified

Throttling implemented

Demo recorded

Ready for evaluation

Author

Vrushali Patil
Backend Developer (Python / Django)