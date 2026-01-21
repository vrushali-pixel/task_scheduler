# Task Scheduler API

A backend service built with **Django**, **Django REST Framework**, **PostgreSQL**, **Celery**, and **Redis** that allows users to create tasks scheduled for future execution.

Tasks are executed asynchronously at the specified time and automatically marked as completed once processed.

This project was developed as a backend assignment to demonstrate **API design, background processing, scheduling, throttling, and system reliability**.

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
↓  
Django REST API  
↓  
PostgreSQL (task metadata)  
↓  
Celery Worker  
↓  
Redis (broker & result backend)

---

## Execution Flow

1. A task is created via the REST API.  
2. Task metadata is stored in PostgreSQL.  
3. The task is scheduled using Celery with an `eta`.  
4. Redis queues the task.  
5. Celery worker executes the task at the scheduled time.  
6. The task is marked as completed in the database.

---

## API Endpoints

### Create Task
**POST** `/api/tasks/`

**Request Body**
```json
{
  "name": "Sample Task",
  "scheduled_time": "2026-01-21T11:30:00Z"
}
```

**Response**
```json
{
  "id": 25,
  "name": "Sample Task",
  "scheduled_time": "2026-01-21T11:30:00Z",
  "is_completed": false,
  "executed_at": null
}
```

---

### List Tasks
**GET** `/api/tasks/`

Returns all tasks along with their execution status.

---

### Retrieve Single Task
**GET** `/api/tasks/{id}/`

Returns details of a specific task.

---

## Task Scheduling Logic

Tasks are scheduled using Celery’s `eta` parameter.

When the scheduled time is reached:
- Celery executes the task  
- `is_completed` is set to `true`  
- `executed_at` is populated with the execution timestamp  

A task remains incomplete until the scheduled time is reached and the worker executes it.

---

## Timezone Handling

- Django is configured with `USE_TZ = True`  
- All timestamps are handled in **UTC**  
- API clients must send `scheduled_time` in ISO-8601 UTC format  

Example:
```
2026-01-21T11:30:00Z
```

---

## Rate Limiting / Throttling

API endpoints are rate-limited.

Excessive requests result in:
```
HTTP 429 Too Many Requests
```

---

## Testing

Tests are written using **pytest** and **pytest-django**.

Run tests:
```bash
pytest
```

---

## Local Setup

1. Clone the Repository
```bash
git clone <repository-url>
cd task_scheduler_project
```

2. Create and Activate Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

3. Install Dependencies
```bash
pip install -r requirements.txt
```

4. Start Required Services  
Ensure PostgreSQL and Redis are running.

5. Run Migrations
```bash
python manage.py migrate
```

6. Start Django Server
```bash
python manage.py runserver
```

7. Start Celery Worker (separate terminal)
```bash
celery -A config worker -l info
```

---

## Demo Video

Demo Video Link:  
(https://drive.google.com/file/d/1CB4v9PKQRtRmSLhG5CL0TmMPG-uPCWwa/view?usp=sharing)

(Postman demo : https://drive.google.com/file/d/18u_iTxPEMcSe-cAGPDjRf-9goaLwvoDj/view?usp=sharing)

## AI Usage Disclosure

AI tools were used for documentation assistance and debugging guidance.  
All core logic, architecture decisions, and final implementation were done manually.

---

## Optional Features (Not Implemented)

- Authentication (JWT / sessions)  
- Docker / docker-compose  
- Metrics dashboards  
- Cloud deployment  

---

## Project Status

- Core requirements implemented  
- Background execution verified  
- Throttling implemented  
- Demo recorded  
- Ready for evaluation  

---

## Author

**Vrushali Patil**  
Backend Developer (Python / Django)
