# Implementation Plan: Advanced Task Features with Event-Driven Architecture

**Branch**: `004-advanced-task-features` | **Date**: 2026-03-06 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/004-advanced-task-features/spec.md`

## Summary

Extend the existing Todo Chatbot backend with advanced task management features (priorities, due dates, tags, search/filter/sort, recurring tasks, reminders) and add event-driven architecture using Apache Kafka for domain event publishing and Dapr for distributed runtime abstraction. The implementation follows a layered approach: database schema changes first, then API endpoints, then background workers, then infrastructure integration.

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**: FastAPI, SQLModel, Pydantic, aiokafka, dapr, dapr-ext-fastapi
**Storage**: Neon Serverless PostgreSQL (extended schema with 4 new tables, 3 new columns on tasks)
**Testing**: pytest, httpx (async test client)
**Target Platform**: Linux server (Docker/Kubernetes)
**Project Type**: Web application (backend focus for this spec)
**Performance Goals**: Search < 1s for 1,000 tasks/user, reminders fire within 60s, events published without blocking user operations
**Constraints**: Stateless backend, JWT auth on all endpoints, user-scoped data isolation
**Scale/Scope**: Up to 1,000 tasks per user, 500 tags per user, 50 tags per task

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Security (NON-NEGOTIABLE) | PASS | All new endpoints require JWT auth; data scoped by user_id; no cross-user access |
| II. Modularity | PASS | New features follow existing layered architecture: models → services → routes |
| III. Reproducibility | PASS | Feature follows spec → plan → tasks → implement workflow |
| IV. Stateless Design | PASS | No in-memory state; reminder worker polls DB; events persisted in outbox table |
| V. Reliability | PASS | Domain events use outbox pattern with retry; reminder scheduling is idempotent |
| VI. Maintainability | PASS | RESTful endpoints, proper HTTP codes, env-based config for Kafka/Dapr |

**Post-Phase 1 Re-check**: All gates still pass. The outbox pattern for events and database-backed reminder scheduling maintain stateless design. Dapr degradation fallback ensures reliability.

## Project Structure

### Documentation (this feature)

```text
specs/004-advanced-task-features/
├── spec.md              # Feature specification
├── plan.md              # This file
├── research.md          # Phase 0: Research decisions
├── data-model.md        # Phase 1: Extended data model
├── quickstart.md        # Phase 1: Setup guide
├── contracts/           # Phase 1: API contracts
│   └── api-contracts.md
├── checklists/
│   └── requirements.md  # Spec quality checklist
└── tasks.md             # Phase 2 output (via /sp.tasks)
```

### Source Code (repository root)

```text
backend/
├── app/
│   ├── api/
│   │   ├── deps.py                   # Existing JWT dependency
│   │   └── routes/
│   │       ├── tasks.py              # MODIFIED: Add filter/sort/search/pagination params
│   │       ├── tags.py               # NEW: Tag CRUD endpoints
│   │       └── reminders.py          # NEW: Reminder CRUD endpoints
│   ├── models/
│   │   ├── task.py                   # MODIFIED: Add priority, due_date, recurrence_rule, parent_task_id
│   │   ├── tag.py                    # NEW: Tag model
│   │   ├── task_tag.py               # NEW: Junction table model
│   │   ├── reminder.py               # NEW: Reminder model
│   │   └── domain_event.py           # NEW: Outbox event model
│   ├── schemas/
│   │   ├── task.py                   # MODIFIED: Extended request/response schemas
│   │   ├── tag.py                    # NEW: Tag schemas
│   │   ├── reminder.py               # NEW: Reminder schemas
│   │   └── event.py                  # NEW: Event envelope schema
│   ├── services/
│   │   ├── task_service.py           # MODIFIED: Add filter/sort/search/pagination, recurrence logic
│   │   ├── tag_service.py            # NEW: Tag management business logic
│   │   ├── reminder_service.py       # NEW: Reminder CRUD and scheduling
│   │   ├── event_service.py          # NEW: Domain event creation and outbox management
│   │   └── recurrence_service.py     # NEW: Recurrence rule processing and next-instance generation
│   ├── workers/
│   │   ├── reminder_worker.py        # NEW: Background worker polling for due reminders
│   │   └── event_publisher.py        # NEW: Outbox publisher (Kafka/Dapr)
│   ├── events/
│   │   ├── publisher.py              # NEW: Abstract event publisher interface
│   │   ├── kafka_publisher.py        # NEW: Direct Kafka publisher
│   │   └── dapr_publisher.py         # NEW: Dapr pub/sub publisher
│   ├── main.py                       # MODIFIED: Register new routes, start background workers
│   ├── config.py                     # MODIFIED: Add Kafka/Dapr config vars
│   └── database.py                   # No changes expected
├── components/                        # NEW: Dapr component YAML files
│   ├── pubsub.yaml
│   └── statestore.yaml
├── docker-compose.kafka.yml           # NEW: Kafka + Zookeeper for local dev
├── requirements.txt                   # MODIFIED: Add aiokafka, dapr dependencies
└── tests/
    ├── unit/
    │   ├── test_task_service.py       # MODIFIED: Test filter/sort/search
    │   ├── test_tag_service.py        # NEW
    │   ├── test_reminder_service.py   # NEW
    │   ├── test_recurrence_service.py # NEW
    │   └── test_event_service.py      # NEW
    └── integration/
        ├── test_tasks_api.py          # MODIFIED: Test extended task endpoints
        ├── test_tags_api.py           # NEW
        ├── test_reminders_api.py      # NEW
        └── test_events.py            # NEW
```

**Structure Decision**: Extends the existing `backend/app/` monolith. New features are added as new modules (models, services, routes) within the existing structure. No microservice split — Dapr is used for pub/sub and state management within the single backend service.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|----------|------------|-------------------------------------|
| Outbox table for events | Guarantees at-least-once delivery without blocking user operations | Direct Kafka publish in request path risks data loss on broker failure and blocks user response |
| Background reminder worker | Reminders must fire at scheduled times independent of user requests | In-request checking only fires when user interacts — misses deadlines |
| Dapr sidecar dependency | Spec requirement; provides infrastructure abstraction | Direct Kafka client works but lacks portability and state management abstraction |

## Implementation Phases

### Phase A: Database Schema Extension (P1 Foundation)

**Agent**: `neon-postgres-manager`

1. Add `priority`, `due_date`, `recurrence_rule`, `parent_task_id` columns to `tasks` table
2. Add `search_vector` generated column with GIN index
3. Create `tags` table with unique constraint on (user_id, name)
4. Create `task_tags` junction table
5. Create `reminders` table with trigger_at index
6. Create `domain_events` outbox table
7. Update SQLModel definitions

**Acceptance**: All tables created, indexes in place, existing data unaffected (new columns have defaults or are nullable).

### Phase B: Priority, Due Dates & Extended Task API (P1)

**Agent**: `fastapi-backend`

1. Update Task model with new fields
2. Update TaskCreate/TaskUpdate schemas to accept priority and due_date
3. Update TaskResponse schema with is_overdue computed field
4. Add priority validation (enum check)
5. Update existing task CRUD endpoints to handle new fields
6. Add filter query parameters to GET /api/tasks: status, priority, overdue, due_from, due_to
7. Add sort query parameters: sort_by, sort_order
8. Add full-text search via `q` parameter
9. Add pagination: page, page_size
10. Update task_service with filtering/sorting/pagination logic

**Acceptance**: Tasks can be created/updated with priority and due date. List endpoint supports all filter/sort/search/pagination combinations. Existing tests still pass.

### Phase C: Tags System (P2)

**Agent**: `fastapi-backend`

1. Create Tag and TaskTag models
2. Create tag schemas (request/response)
3. Create tag_service with CRUD logic
4. Create POST /api/tasks/{task_id}/tags endpoint
5. Create DELETE /api/tasks/{task_id}/tags/{tag_name} endpoint
6. Create GET /api/tags endpoint (list user tags with counts)
7. Add tag filter to GET /api/tasks
8. Include tags in TaskResponse
9. Handle tag creation on task create (tags field in TaskCreate)

**Acceptance**: Tags can be added/removed from tasks. Tasks can be filtered by tag. User tag list returns all tags with task counts.

### Phase D: Recurring Tasks (P2)

**Agent**: `fastapi-backend`

1. Create RecurrenceRuleSchema (Pydantic validation)
2. Create recurrence_service with next-date calculation logic
3. Handle recurrence_rule in TaskCreate/TaskUpdate
4. On task completion: if recurring, generate next instance via recurrence_service
5. New instance inherits title, description, priority, tags, recurrence_rule
6. Set parent_task_id linking to original task
7. Handle monthly edge cases (31st → last day of month)
8. Allow cancellation of recurrence (set active=false)

**Acceptance**: Recurring tasks generate next instance on completion. All recurrence types (daily, weekly, monthly, custom) work. Edge cases handled.

### Phase E: Reminders (P2)

**Agent**: `fastapi-backend`

1. Create Reminder model and schemas
2. Create reminder_service (CRUD + trigger_at computation)
3. Create POST /api/tasks/{task_id}/reminders endpoint
4. Create GET /api/tasks/{task_id}/reminders endpoint
5. Create DELETE /api/tasks/{task_id}/reminders/{id} endpoint
6. Validate: task must have due_date for reminder
7. Auto-cancel reminders when task completed/deleted
8. Create reminder_worker (background polling every 30s)
9. Worker marks reminders as fired and creates domain events

**Acceptance**: Reminders can be created/listed/deleted. Worker fires reminders at correct time. Reminders cancelled on task completion.

### Phase F: Event-Driven Architecture — Kafka (P3)

**Agent**: `fastapi-backend`

1. Create DomainEvent model (outbox table)
2. Create event_service (create events, mark published)
3. Create abstract event publisher interface
4. Create kafka_publisher using aiokafka
5. Create event_publisher worker (polls outbox, publishes to Kafka)
6. Integrate event creation into task_service (create, update, complete, delete)
7. Integrate event creation into recurrence_service (recurring.generated)
8. Integrate event creation into reminder_worker (reminder.triggered)
9. Add docker-compose.kafka.yml for local Kafka
10. Handle publish failures with retry and logging

**Acceptance**: All task lifecycle events appear in Kafka topics. Events are not lost on broker failure (outbox pattern). User operations not blocked.

### Phase G: Distributed Runtime — Dapr (P3)

**Agent**: `fastapi-backend`

1. Create dapr_publisher (publishes via Dapr HTTP API)
2. Create Dapr component YAML files (pubsub, statestore)
3. Update event_publisher worker to use Dapr when available
4. Implement graceful degradation (fallback to direct Kafka or log-only)
5. Update config.py with DAPR_ENABLED, DAPR_HTTP_PORT, etc.
6. Test with Dapr sidecar running
7. Test without Dapr sidecar (degraded mode)

**Acceptance**: Events published via Dapr pub/sub when sidecar available. Application functions normally without Dapr. State operations work through Dapr state API.

### Phase H: Testing & Integration (All)

**Agent**: `fastapi-backend`

1. Unit tests for all new services
2. Integration tests for all new endpoints
3. Test filter/sort/search combinations
4. Test recurring task generation
5. Test reminder firing
6. Test event publishing (mock Kafka)
7. Test graceful degradation
8. Regression tests for existing functionality

**Acceptance**: All tests pass. No regressions in existing CRUD/auth/chat functionality.

## Agent Routing Summary

| Phase | Primary Agent | Secondary Agent |
|-------|--------------|-----------------|
| A (Schema) | `neon-postgres-manager` | — |
| B (Priority/Due/Filter) | `fastapi-backend` | `neon-postgres-manager` |
| C (Tags) | `fastapi-backend` | `neon-postgres-manager` |
| D (Recurring) | `fastapi-backend` | — |
| E (Reminders) | `fastapi-backend` | — |
| F (Kafka) | `fastapi-backend` | — |
| G (Dapr) | `fastapi-backend` | — |
| H (Testing) | `fastapi-backend` | — |

## Risks and Mitigations

1. **Kafka dependency in dev/test**: Mitigated by docker-compose setup and KAFKA_ENABLED flag. All features work without Kafka (events just logged).
2. **Reminder timing accuracy**: Polling every 30s means reminders can fire up to 30s late. Acceptable per SC-006 (within 60s). Can reduce interval if needed.
3. **Search performance at scale**: PostgreSQL tsvector with GIN index handles well up to 100K+ rows. For this scale (1,000 tasks/user) there is no concern.

## Follow-ups

- Frontend UI updates for priority, due dates, tags, search, filter, sort (separate spec)
- AI chat agent MCP tools for new features (set priority, add tag, search, etc.)
- Email/SMS notification delivery for triggered reminders
