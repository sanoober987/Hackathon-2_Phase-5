# Tasks: Advanced Task Features with Event-Driven Architecture

**Input**: Design documents from `/specs/004-advanced-task-features/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api-contracts.md

**Tests**: Not explicitly requested in the feature specification. Test tasks are omitted.

**Organization**: Tasks grouped by user story (7 stories: US1-US7) in priority order (P1, P2, P3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Exact file paths included in descriptions

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Install new dependencies and create project scaffolding for advanced features

- [x] T001 Add aiokafka, dapr, dapr-ext-fastapi to backend/requirements.txt
- [x] T002 Add KAFKA_BOOTSTRAP_SERVERS, KAFKA_ENABLED, DAPR_HTTP_PORT, DAPR_ENABLED, DAPR_PUBSUB_NAME, DAPR_STATE_STORE_NAME, REMINDER_POLL_INTERVAL_SECONDS, REMINDER_BATCH_SIZE to backend/app/config.py
- [x] T003 [P] Create docker-compose.kafka.yml at backend/docker-compose.kafka.yml with Kafka + Zookeeper services
- [x] T004 [P] Create Dapr pub/sub component file at backend/components/pubsub.yaml
- [x] T005 [P] Create Dapr state store component file at backend/components/statestore.yaml

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Database schema changes and shared models/services that ALL user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Create database migration script backend/app/migrations/004_add_advanced_task_features.py to run the SQL migration from data-model.md (add priority, due_date, recurrence_rule, parent_task_id columns to tasks; create tags, task_tags, reminders, domain_events tables; add all indexes)
- [x] T007 Update Task SQLModel in backend/app/models/task.py to add priority (default "medium"), due_date (nullable), recurrence_rule (JSON nullable), parent_task_id (nullable FK) fields
- [x] T008 [P] Create Tag SQLModel in backend/app/models/tag.py with id, user_id, name, created_at and unique constraint on (user_id, name)
- [x] T009 [P] Create TaskTag SQLModel in backend/app/models/task_tag.py with composite PK (task_id, tag_id)
- [x] T010 [P] Create Reminder SQLModel in backend/app/models/reminder.py with id, task_id, user_id, offset_minutes, trigger_at, fired, created_at
- [x] T011 [P] Create DomainEvent SQLModel in backend/app/models/domain_event.py with id, event_type, user_id, entity_id, payload, published, created_at
- [x] T012 [P] Create event envelope schema in backend/app/schemas/event.py (EventEnvelope with id, type, source, time, user_id, data)
- [x] T013 Create event_service in backend/app/services/event_service.py with create_event() to insert into domain_events outbox table (depends on T011)

**Checkpoint**: Foundation ready — all tables exist, models defined, event outbox service available

---

## Phase 3: User Story 1 — Set Priority and Due Date on Tasks (Priority: P1) 🎯 MVP

**Goal**: Users can assign priority levels (urgent/high/medium/low) and due dates to tasks, with overdue flagging

**Independent Test**: Create a task with priority "high" and due_date, verify both persisted. Update priority, verify change. Create task without due_date, verify no overdue flag.

### Implementation for User Story 1

- [x] T014 [P] [US1] Create extended task schemas in backend/app/schemas/task.py: update TaskCreate with priority (default "medium"), due_date (optional), tags (optional list[str]), recurrence_rule (optional); update TaskUpdate with priority, due_date, recurrence_rule; create TaskResponse with is_overdue computed field and tags list; create TaskListResponse with pagination fields (tasks, total, page, page_size, total_pages)
- [x] T015 [P] [US1] Create RecurrenceRuleSchema Pydantic model in backend/app/schemas/task.py with type (daily/weekly/monthly/custom), interval, days_of_week, day_of_month, active fields and validation
- [x] T016 [US1] Update task_service in backend/app/services/task_service.py: modify create_task to accept and persist priority and due_date; modify update_task to accept priority and due_date updates; add is_overdue computation (due_date < now and not completed)
- [x] T017 [US1] Update existing task CRUD routes in backend/app/api/routes/tasks.py to pass priority and due_date through create/update, and return extended TaskResponse with is_overdue and tags fields
- [x] T018 [US1] Integrate event_service into task_service: emit task.created event on create, task.updated on update, task.completed on completion, task.deleted on delete in backend/app/services/task_service.py

**Checkpoint**: Tasks support priority and due dates. Default priority is "medium". Overdue flag computed correctly. Events recorded in outbox.

---

## Phase 4: User Story 2 — Search, Filter, and Sort Tasks (Priority: P1)

**Goal**: Users can search tasks by keyword, filter by status/priority/tags/overdue/date-range, sort by multiple fields, with pagination

**Independent Test**: Create 20+ tasks with varying properties. Search for keyword, verify matches. Filter by priority "high", verify only high tasks returned. Sort by due_date asc, verify order. Combine filters, verify intersection. Paginate results.

### Implementation for User Story 2

- [x] T019 [US2] Implement filter/sort/search/pagination logic in backend/app/services/task_service.py: add get_tasks method accepting q (search), status, priority, tag, overdue, due_from, due_to, sort_by, sort_order, page, page_size parameters; build dynamic SQLAlchemy query with full-text search via search_vector, tag JOIN filtering, priority/status/overdue/date-range filters; implement offset pagination with total count
- [x] T020 [US2] Update GET /api/tasks route in backend/app/api/routes/tasks.py to accept all query parameters (q, status, priority, tag, overdue, due_from, due_to, sort_by, sort_order, page, page_size) and return TaskListResponse with pagination metadata

**Checkpoint**: Full search/filter/sort/pagination working on GET /api/tasks. All filter combinations return correct results.

---

## Phase 5: User Story 3 — Organize Tasks with Tags (Priority: P2)

**Goal**: Users can add/remove tags on tasks, filter tasks by tag, and list all their tags with counts

**Independent Test**: Create task with tags ["work", "important"]. Add another tag. Remove a tag. Filter tasks by tag "work". List all user tags with counts.

### Implementation for User Story 3

- [x] T021 [P] [US3] Create tag schemas in backend/app/schemas/tag.py: TagCreate (tags: list[str]), TagResponse (task_id, tags), TagListItem (name, task_count), TagListResponse (tags, total)
- [x] T022 [US3] Create tag_service in backend/app/services/tag_service.py: add_tags_to_task (create-or-get tags, link via task_tags), remove_tag_from_task, get_user_tags (with task counts via COUNT JOIN), get_task_tags; validate tag names with regex ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,49}$; enforce max 50 tags/task and 500 tags/user
- [x] T023 [US3] Create tag routes in backend/app/api/routes/tags.py: POST /api/tasks/{task_id}/tags, DELETE /api/tasks/{task_id}/tags/{tag_name}, GET /api/tags
- [x] T024 [US3] Register tags router in backend/app/main.py
- [x] T025 [US3] Update task create flow in backend/app/services/task_service.py to handle optional tags field in TaskCreate (create tags and link them during task creation)
- [x] T026 [US3] Update TaskResponse serialization in backend/app/services/task_service.py to include tags list by joining task_tags and tags tables

**Checkpoint**: Full tag CRUD working. Tasks filterable by tag via GET /api/tasks?tag=work. GET /api/tags returns all user tags with counts.

---

## Phase 6: User Story 4 — Set Up Recurring Tasks (Priority: P2)

**Goal**: Users can define recurrence patterns on tasks; completing a recurring task auto-generates the next instance

**Independent Test**: Create task with recurrence_rule daily. Complete it. Verify new task created with next due date. Edit recurrence to weekly. Complete again. Verify correct next date. Cancel recurrence. Complete — no new task generated.

### Implementation for User Story 4

- [x] T027 [P] [US4] Create recurrence_service in backend/app/services/recurrence_service.py: calculate_next_due_date for daily/weekly/monthly/custom types; handle monthly edge cases (31st in short months → last day); generate_next_instance that clones task with new due_date and parent_task_id
- [x] T028 [US4] Integrate recurrence into task completion flow in backend/app/services/task_service.py: when a task with active recurrence_rule is marked complete, call recurrence_service.generate_next_instance; emit task.recurring.generated event via event_service
- [x] T029 [US4] Update PUT /api/tasks/{task_id} in backend/app/api/routes/tasks.py to support updating recurrence_rule (including setting active=false to cancel)

**Checkpoint**: Recurring tasks generate next instance on completion. All recurrence types work. Edge cases handled (month-end). Recurrence can be cancelled.

---

## Phase 7: User Story 5 — Receive Due Date Reminders (Priority: P2)

**Goal**: Users can set time-offset reminders on tasks with due dates; reminders fire at scheduled time as events

**Independent Test**: Create task with due_date. Add reminder with offset_minutes=1440. Verify trigger_at = due_date - 1 day. When trigger_at passes, verify reminder.triggered event created. Complete task, verify pending reminders cancelled.

### Implementation for User Story 5

- [x] T030 [P] [US5] Create reminder schemas in backend/app/schemas/reminder.py: ReminderCreate (offset_minutes: int > 0), ReminderResponse (id, task_id, offset_minutes, trigger_at, fired, created_at), ReminderListResponse (reminders: list)
- [x] T031 [US5] Create reminder_service in backend/app/services/reminder_service.py: create_reminder (validate task has due_date, compute trigger_at = due_date - offset_minutes, persist), list_reminders (by task_id), delete_reminder, cancel_task_reminders (mark all unfired reminders for a task as cancelled on task complete/delete), get_due_reminders (query WHERE trigger_at <= now AND fired = false LIMIT batch_size)
- [x] T032 [US5] Create reminder routes in backend/app/api/routes/reminders.py: POST /api/tasks/{task_id}/reminders, GET /api/tasks/{task_id}/reminders, DELETE /api/tasks/{task_id}/reminders/{reminder_id}
- [x] T033 [US5] Register reminders router in backend/app/main.py
- [x] T034 [US5] Create reminder_worker in backend/app/workers/reminder_worker.py: async background task that polls get_due_reminders every REMINDER_POLL_INTERVAL_SECONDS, marks them fired, creates reminder.triggered events via event_service
- [x] T035 [US5] Integrate reminder cancellation into task_service: when task completed or deleted, call reminder_service.cancel_task_reminders in backend/app/services/task_service.py
- [x] T036 [US5] Start reminder_worker as background task on application startup in backend/app/main.py

**Checkpoint**: Reminders CRUD working. Worker fires due reminders and emits events. Reminders auto-cancelled on task completion/deletion.

---

## Phase 8: User Story 6 — Event-Driven Architecture with Kafka (Priority: P3)

**Goal**: All task lifecycle events published to Kafka topics via outbox pattern; publishing does not block user operations

**Independent Test**: Create/update/complete/delete a task. Consume from Kafka task-events topic. Verify events match operations with correct payloads. Disable Kafka, perform operations — verify no user-facing errors.

### Implementation for User Story 6

- [x] T037 [P] [US6] Create abstract event publisher interface in backend/app/events/publisher.py with async publish(event) method
- [x] T038 [P] [US6] Create kafka_publisher in backend/app/events/kafka_publisher.py implementing publisher interface using aiokafka; topic routing by event_type prefix; retry with exponential backoff on failure
- [x] T039 [US6] Create event_publisher worker in backend/app/workers/event_publisher.py: async background task that polls domain_events for unpublished events, publishes via configured publisher, marks published=true; handles failures with retry and logging
- [x] T040 [US6] Start event_publisher worker as background task on application startup in backend/app/main.py (alongside reminder_worker)

**Checkpoint**: Events flow from outbox to Kafka. Failures retried. User operations never blocked by event publishing.

---

## Phase 9: User Story 7 — Distributed Runtime with Dapr (Priority: P3)

**Goal**: Application uses Dapr sidecar for pub/sub and state management; graceful degradation when Dapr unavailable

**Independent Test**: Run app with Dapr sidecar. Publish event — verify Dapr routes to Kafka. Run without Dapr sidecar — verify app still functions (events logged, not published).

### Implementation for User Story 7

- [x] T041 [P] [US7] Create dapr_publisher in backend/app/events/dapr_publisher.py implementing publisher interface; publish via Dapr HTTP API (POST http://localhost:{DAPR_HTTP_PORT}/v1.0/publish/{pubsub-name}/{topic}); handle sidecar unavailable with graceful fallback
- [x] T042 [US7] Update event_publisher worker in backend/app/workers/event_publisher.py to select publisher based on DAPR_ENABLED config: use dapr_publisher when Dapr available, fall back to kafka_publisher, then to log-only
- [x] T043 [US7] Implement graceful degradation in backend/app/events/dapr_publisher.py: catch connection errors to Dapr sidecar, log warning, return failure so worker can retry or fall back

**Checkpoint**: Dapr pub/sub working when sidecar present. Application fully functional without Dapr.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Final integration, cleanup, and validation

- [x] T044 [P] Verify all new routes are registered and documented in backend/app/main.py
- [x] T045 [P] Validate all error responses follow the standard format (detail, status_code, error_code) per contracts/api-contracts.md across backend/app/api/routes/tags.py, reminders.py, tasks.py
- [x] T046 Run quickstart.md verification steps end-to-end to validate feature completeness
- [x] T047 Verify existing task CRUD and auth endpoints still work (regression check)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Phase 1 (config + deps) — BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Phase 2
- **US2 (Phase 4)**: Depends on Phase 2 + Phase 3 (needs extended task schemas/service)
- **US3 (Phase 5)**: Depends on Phase 2 (can run in parallel with US1/US2 but benefits from task schema updates)
- **US4 (Phase 6)**: Depends on Phase 3 (needs due_date and priority fields)
- **US5 (Phase 7)**: Depends on Phase 3 (needs due_date field) + Phase 2 (event_service)
- **US6 (Phase 8)**: Depends on Phase 2 (event_service and outbox table)
- **US7 (Phase 9)**: Depends on Phase 8 (Kafka publisher)
- **Polish (Phase 10)**: Depends on all prior phases

### User Story Dependencies

- **US1 (P1)**: Foundation only → MVP candidate
- **US2 (P1)**: US1 (needs extended task model with priority/due_date for filter/sort)
- **US3 (P2)**: Foundation only (tags are independent), but task creation integration needs US1 schemas
- **US4 (P2)**: US1 (needs due_date for recurrence, needs task completion flow)
- **US5 (P2)**: US1 (needs due_date), Foundation (event_service)
- **US6 (P3)**: Foundation (event_service already creates outbox entries)
- **US7 (P3)**: US6 (needs Kafka publisher to wrap with Dapr)

### Within Each User Story

- Schemas/models before services
- Services before routes
- Core logic before integration points
- Route registration in main.py after routes created

### Parallel Opportunities

- T003, T004, T005 (infrastructure files — all parallel)
- T008, T009, T010, T011, T012 (independent models/schemas — all parallel)
- T014, T015 (US1 schemas — parallel)
- T021 (US3 schema) can parallel with US1 implementation
- T027 (US4 recurrence service) can parallel with US3 implementation
- T030 (US5 reminder schema) can parallel with US4 implementation
- T037, T038 (US6 publisher interface + kafka impl — parallel)
- T041 (US7 dapr publisher) can parallel with US6 worker
- T044, T045 (polish — parallel)

---

## Parallel Example: Foundation Phase

```bash
# Launch all independent model files together:
Task: "Create Tag SQLModel in backend/app/models/tag.py"
Task: "Create TaskTag SQLModel in backend/app/models/task_tag.py"
Task: "Create Reminder SQLModel in backend/app/models/reminder.py"
Task: "Create DomainEvent SQLModel in backend/app/models/domain_event.py"
Task: "Create event envelope schema in backend/app/schemas/event.py"
```

## Parallel Example: US6 Kafka

```bash
# Launch publisher interface and kafka implementation together:
Task: "Create abstract event publisher in backend/app/events/publisher.py"
Task: "Create kafka_publisher in backend/app/events/kafka_publisher.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1 (Priority + Due Date)
4. **STOP and VALIDATE**: Create task with priority/due_date, verify persistence and overdue flag
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundation → Infrastructure ready
2. US1 (Priority/Due Date) → Test → Deploy (MVP!)
3. US2 (Search/Filter/Sort) → Test → Deploy
4. US3 (Tags) → Test → Deploy
5. US4 (Recurring) → Test → Deploy
6. US5 (Reminders) → Test → Deploy
7. US6 (Kafka Events) → Test → Deploy
8. US7 (Dapr) → Test → Deploy

### Suggested MVP Scope

User Story 1 (Priority & Due Date) is the minimum viable increment. It extends existing tasks with the two most fundamental organization features and enables all subsequent stories.

---

## Summary

| Metric | Value |
|--------|-------|
| **Total tasks** | 47 |
| **Phase 1 (Setup)** | 5 tasks |
| **Phase 2 (Foundation)** | 8 tasks |
| **Phase 3 (US1 - Priority/Due Date)** | 5 tasks |
| **Phase 4 (US2 - Search/Filter/Sort)** | 2 tasks |
| **Phase 5 (US3 - Tags)** | 6 tasks |
| **Phase 6 (US4 - Recurring)** | 3 tasks |
| **Phase 7 (US5 - Reminders)** | 7 tasks |
| **Phase 8 (US6 - Kafka)** | 4 tasks |
| **Phase 9 (US7 - Dapr)** | 3 tasks |
| **Phase 10 (Polish)** | 4 tasks |
| **Parallel opportunities** | 20+ tasks marked [P] |
| **Format validation** | ALL tasks follow checklist format ✓ |
