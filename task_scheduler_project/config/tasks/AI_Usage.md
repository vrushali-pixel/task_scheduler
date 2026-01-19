# AI Usage Log — Task Scheduler Backend

## Purpose
This document explains how AI assistance (ChatGPT) was used during the development of this project.  
AI was used as a **supporting tool** for design guidance, debugging, and drafting boilerplate code.  
All final decisions, modifications, testing, and commits were performed by the developer.

---

## AI Tool Used
- Tool: ChatGPT
- Usage type: Guidance, code suggestions, debugging support, documentation drafting
- Role of AI: Assistant, not an autonomous code generator

---

## Areas Where AI Was Used

### 1. System Design & Architecture
**Prompt examples:**
- “Design a Django backend to schedule tasks and execute them using Celery and Redis.”

**AI Contribution:**
- Suggested overall architecture using Django, Django REST Framework, PostgreSQL, Celery, and Redis.
- Explained task scheduling flow and background execution.

**Action Taken:**
- Architecture was accepted and implemented.
- Minor adjustments were made to fit local environment and assignment constraints.

---

### 2. Django Models, Serializers, and Views
**Prompt examples:**
- “Create a Task model for scheduled execution.”
- “Provide a DRF ViewSet for creating and listing tasks.”

**AI Contribution:**
- Suggested model fields, serializers, and DRF `ModelViewSet` structure.

**Action Taken:**
- Code was reviewed, adapted, and implemented.
- Field names, ordering, and logic were adjusted manually.
- Validation behavior was verified through API testing.

---

### 3. Celery & Redis Integration
**Prompt examples:**
- “How to configure Celery with Django?”
- “How to execute a task at a scheduled time?”

**AI Contribution:**
- Provided sample Celery configuration and usage of `apply_async`.
- Suggested retry mechanisms for background tasks.

**Action Taken:**
- Celery configuration was implemented with local Redis.
- Retry logic and logging were added manually.
- Tasks were tested by direct execution and API-triggered scheduling.

---

### 4. Debugging & Environment Setup
**Prompt examples:**
- “Fix psycopg2 OperationalError with PostgreSQL.”
- “Django cannot find rest_framework.”

**AI Contribution:**
- Step-by-step debugging checklist for:
  - PostgreSQL service issues
  - Port mismatches
  - Virtual environment dependency isolation

**Action Taken:**
- Followed debugging steps exactly.
- Fixed database configuration and dependency installation.
- Verified fixes by running migrations and APIs.

---

### 5. Testing
**Prompt examples:**
- “Write pytest tests for Django REST APIs.”
- “Test Celery task execution without Redis.”

**AI Contribution:**
- Provided pytest templates for API and worker tests.

**Action Taken:**
- Tests were adapted to project structure.
- Imports, time handling, and assertions were adjusted.
- Tests were executed locally using `pytest`.

---

### 6. Production-Aware Enhancements
**Prompt examples:**
- “Add rate limiting safely in DRF.”
- “Add basic logging to Django and Celery.”

**AI Contribution:**
- Suggested DRF throttling configuration.
- Suggested minimal logging setup.

**Action Taken:**
- Rate limiting and logging were implemented.
- Advanced features (Docker, full metrics stack) were intentionally deferred.

---

## What Was Modified or Rejected

### Modified
- Port numbers and database credentials
- Celery retry settings
- Logging verbosity
- Test timing and timezone handling

### Rejected / Deferred
- Full Docker & docker-compose setup (deferred due to time and Windows environment complexity)
- JWT authentication (documented as a future improvement)
- Advanced metrics (Prometheus/Grafana)

---

## Developer Verification Statement
All AI-generated suggestions were:
- Reviewed line by line
- Adapted to project requirements
- Tested locally (API requests, Celery execution, tests)
- Committed only after verification

AI was used strictly as an **assistant**, not as a replacement for understanding or decision-making.

---

## Reproducibility
Anyone reviewing this project can:
1. Follow the README to run the project.
2. Inspect commit history to see incremental development.
3. Refer to this file to understand where AI assistance influenced decisions.

---

## Final Note
The final codebase reflects the developer’s understanding and implementation choices.  
AI accelerated learning and troubleshooting but did not bypass design, testing, or reasoning.
