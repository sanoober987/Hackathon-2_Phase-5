# Feature Specification: Advanced Task Features with Event-Driven Architecture

**Feature Branch**: `004-advanced-task-features`
**Created**: 2026-03-06
**Status**: Draft
**Input**: User description: "Advanced Features: Recurring Tasks, Due Dates & Reminders, Priorities, Tags, Search, Filter, Sort, Kafka event-driven architecture, Dapr distributed application runtime"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Set Priority and Due Date on Tasks (Priority: P1)

As a user, I want to assign priority levels and due dates to my tasks so that I can focus on what matters most and meet my deadlines.

**Why this priority**: Priorities and due dates are the most fundamental task organization features. They directly impact how users decide what to work on next and are prerequisites for sorting, filtering, and reminder functionality.

**Independent Test**: Can be fully tested by creating a task with a priority level and due date, then verifying both are persisted and returned correctly.

**Acceptance Scenarios**:

1. **Given** a user creating a new task, **When** they set priority to "high" and due date to "2026-03-15", **Then** the system creates the task with the specified priority and due date.
2. **Given** a user with an existing task, **When** they update the priority from "medium" to "urgent", **Then** the system updates the priority and reflects the change immediately.
3. **Given** a user with an existing task, **When** they set a due date in the past, **Then** the system accepts the date and marks the task as overdue.
4. **Given** a user creating a task, **When** they do not set a priority, **Then** the system defaults to "medium" priority.
5. **Given** a user creating a task, **When** they do not set a due date, **Then** the task is created without a due date and is not flagged as overdue.

---

### User Story 2 - Search, Filter, and Sort Tasks (Priority: P1)

As a user, I want to search my tasks by keyword, filter by status/priority/tags, and sort by different criteria so that I can quickly find and organize my work.

**Why this priority**: With growing task lists, users need efficient ways to locate and organize tasks. Search, filter, and sort are essential for usability at scale and enable productive task management.

**Independent Test**: Can be fully tested by creating multiple tasks with varying properties, then searching, filtering, and sorting to verify correct results.

**Acceptance Scenarios**:

1. **Given** a user with 20 tasks, **When** they search for "meeting", **Then** the system returns only tasks whose title or description contains "meeting" (case-insensitive).
2. **Given** a user with tasks of varying priorities, **When** they filter by priority "high", **Then** the system returns only high-priority tasks.
3. **Given** a user with completed and incomplete tasks, **When** they filter by status "completed", **Then** the system returns only completed tasks.
4. **Given** a user with tasks, **When** they sort by due date ascending, **Then** tasks are returned with earliest due dates first, and tasks without due dates appear last.
5. **Given** a user with tasks, **When** they sort by priority descending, **Then** tasks are returned in order: urgent, high, medium, low.
6. **Given** a user with tasks, **When** they apply multiple filters (priority "high" AND status "incomplete"), **Then** the system returns tasks matching all criteria.

---

### User Story 3 - Organize Tasks with Tags (Priority: P2)

As a user, I want to add tags/labels to my tasks so that I can categorize and group related work items across different contexts (e.g., "work", "personal", "project-x").

**Why this priority**: Tags provide flexible, user-defined categorization that complements the fixed priority system. They enable cross-cutting organization without rigid folder structures.

**Independent Test**: Can be fully tested by creating tasks with tags, then filtering by tags and verifying correct grouping.

**Acceptance Scenarios**:

1. **Given** a user creating a task, **When** they add tags "work" and "urgent-review", **Then** the task is created with both tags attached.
2. **Given** a user with tagged tasks, **When** they filter by tag "work", **Then** the system returns only tasks tagged with "work".
3. **Given** a user with an existing task, **When** they add a new tag "important", **Then** the tag is added without removing existing tags.
4. **Given** a user with an existing task tagged "draft", **When** they remove the "draft" tag, **Then** only that tag is removed; other tags remain.
5. **Given** a user, **When** they request a list of all their tags, **Then** the system returns all unique tags the user has used across their tasks.

---

### User Story 4 - Set Up Recurring Tasks (Priority: P2)

As a user, I want to create recurring tasks that automatically regenerate on a schedule so that I don't have to manually re-create routine work items (e.g., "Weekly standup prep" every Monday).

**Why this priority**: Recurring tasks automate routine task management, reducing manual effort. This is a significant productivity enhancement but requires the foundational task features to be in place first.

**Independent Test**: Can be fully tested by creating a recurring task, triggering the recurrence, and verifying a new task instance is generated with the correct properties.

**Acceptance Scenarios**:

1. **Given** a user creating a task, **When** they set recurrence to "weekly on Monday", **Then** the system records the recurrence rule on the task.
2. **Given** a recurring task set to "daily", **When** the user completes the current instance, **Then** the system automatically creates a new task instance with the next due date.
3. **Given** a recurring task set to "monthly on the 15th", **When** the current instance is completed on March 15, **Then** the next instance is created with due date April 15.
4. **Given** a user with a recurring task, **When** they delete the task and choose "delete all future occurrences", **Then** the recurrence is cancelled and no future instances are generated.
5. **Given** a user with a recurring task, **When** they edit the recurrence pattern from "weekly" to "biweekly", **Then** future instances follow the updated pattern.

---

### User Story 5 - Receive Due Date Reminders (Priority: P2)

As a user, I want to receive reminders before a task's due date so that I am notified in advance and can complete tasks on time.

**Why this priority**: Reminders proactively notify users about upcoming deadlines, converting passive due dates into active nudges. This depends on due dates being implemented first (Story 1).

**Independent Test**: Can be fully tested by setting a reminder on a task with a due date and verifying the reminder event is generated at the correct time.

**Acceptance Scenarios**:

1. **Given** a task with due date "2026-03-15" and reminder set to "1 day before", **When** the date reaches March 14, **Then** the system generates a reminder notification for the user.
2. **Given** a task with due date and reminder set to "1 hour before", **When** the reminder time arrives, **Then** the user receives a notification with the task title and due date.
3. **Given** a task with no due date, **When** the user attempts to set a reminder, **Then** the system returns an error indicating a due date is required for reminders.
4. **Given** a task with a reminder, **When** the user completes the task before the reminder fires, **Then** the reminder is cancelled automatically.
5. **Given** a user, **When** they set multiple reminders on a single task (e.g., "1 day before" and "1 hour before"), **Then** both reminders fire at their scheduled times.

---

### User Story 6 - Event-Driven Architecture with Kafka (Priority: P3)

As a system operator, I want task lifecycle events (created, updated, completed, deleted, reminder-triggered) to be published to a message broker so that other services can react to task changes asynchronously without tight coupling.

**Why this priority**: Event-driven architecture enables scalability and loose coupling for future integrations (notifications, analytics, audit trails). This is infrastructure-level work that enhances the system but doesn't directly add user-facing features.

**Independent Test**: Can be fully tested by performing a task operation, then consuming the corresponding event from the message broker and verifying its payload matches the operation.

**Acceptance Scenarios**:

1. **Given** a user creates a task, **When** the task is persisted, **Then** a "task.created" event is published containing the task data and user ID.
2. **Given** a user completes a task, **When** the completion is persisted, **Then** a "task.completed" event is published containing the task ID and completion timestamp.
3. **Given** a reminder is due, **When** the reminder fires, **Then** a "reminder.triggered" event is published containing the task and reminder details.
4. **Given** the message broker is temporarily unavailable, **When** an event fails to publish, **Then** the system retries with exponential backoff and logs the failure without blocking the user operation.
5. **Given** multiple events are published, **When** a consumer reads events, **Then** events are ordered by timestamp within each topic partition.

---

### User Story 7 - Distributed Runtime with Dapr (Priority: P3)

As a system operator, I want the application to use Dapr for service invocation, state management, and pub/sub messaging so that the system is portable across infrastructure and simplifies distributed application patterns.

**Why this priority**: Dapr provides runtime abstraction over infrastructure concerns (message brokers, state stores, service discovery). It builds on top of the Kafka integration and is the final architectural enhancement.

**Independent Test**: Can be fully tested by deploying the application with Dapr sidecars and verifying service-to-service communication, pub/sub event delivery, and state operations work through Dapr APIs.

**Acceptance Scenarios**:

1. **Given** the application is deployed with Dapr sidecars, **When** the backend publishes a task event, **Then** Dapr routes the event to the configured pub/sub component (Kafka).
2. **Given** Dapr is configured with a state store component, **When** the application stores or retrieves reminder state, **Then** the operation succeeds through the Dapr state API.
3. **Given** multiple microservices need to communicate, **When** one service invokes another, **Then** the invocation goes through Dapr service-to-service discovery.
4. **Given** the Dapr sidecar is unavailable, **When** the application attempts a Dapr operation, **Then** the system falls back gracefully and logs the error without crashing.

---

### Edge Cases

- What happens when a user sets a due date and then changes their timezone? Due dates are stored in UTC; display is converted to the user's local time.
- What happens when a recurring task's recurrence day doesn't exist in a month (e.g., "monthly on the 31st" in February)? The system uses the last day of the month as fallback.
- What happens when a user applies conflicting filters (e.g., priority "high" with no matching tasks)? The system returns an empty result set with a count of zero.
- What happens when a search query contains special characters? Special characters are escaped and treated as literal text in search.
- What happens when Kafka is down during event publishing? Events are queued locally and retried; user operations are not blocked.
- What happens when a tag name exceeds the maximum length? The system returns a validation error (max 50 characters per tag).
- What happens when a user has hundreds of tags? The tag list endpoint returns all tags; pagination is supported.
- How does the system handle concurrent reminder scheduling? Reminder scheduling is idempotent — duplicate triggers for the same reminder are deduplicated.

## Requirements *(mandatory)*

### Functional Requirements

**Priority & Due Dates (Intermediate/Advanced)**
- **FR-001**: System MUST allow users to assign a priority level (urgent, high, medium, low) to any task, defaulting to "medium".
- **FR-002**: System MUST allow users to set an optional due date (date and optional time) on any task.
- **FR-003**: System MUST automatically flag tasks as "overdue" when the current date passes the due date and the task is incomplete.
- **FR-004**: System MUST allow users to update priority and due date on existing tasks.

**Tags (Intermediate)**
- **FR-005**: System MUST allow users to attach zero or more tags to a task.
- **FR-006**: System MUST enforce unique tag names per task (no duplicate tags on one task).
- **FR-007**: System MUST allow users to add and remove individual tags from existing tasks.
- **FR-008**: System MUST provide a list of all unique tags used by a specific user.
- **FR-009**: Tag names MUST be between 1 and 50 characters, alphanumeric with hyphens and underscores allowed.

**Search, Filter, Sort (Intermediate)**
- **FR-010**: System MUST support full-text search across task title and description fields (case-insensitive).
- **FR-011**: System MUST support filtering tasks by: completion status, priority level, tag(s), overdue status, and date range.
- **FR-012**: System MUST support sorting tasks by: created date, due date, priority, title (alphabetical), and updated date.
- **FR-013**: System MUST support combining multiple filters and a sort order in a single query.
- **FR-014**: System MUST support pagination of filtered/sorted results with configurable page size (default 20, max 100).

**Recurring Tasks (Advanced)**
- **FR-015**: System MUST allow users to define a recurrence pattern on a task: daily, weekly (with day selection), monthly (with day-of-month), and custom interval (every N days).
- **FR-016**: System MUST automatically generate the next task instance when a recurring task is completed.
- **FR-017**: The generated instance MUST inherit the parent task's title, description, priority, tags, and recurrence rule.
- **FR-018**: System MUST allow users to modify or cancel a recurrence pattern on existing tasks.
- **FR-019**: System MUST handle edge cases for monthly recurrence (e.g., 31st in a 30-day month falls back to last day).

**Reminders (Advanced)**
- **FR-020**: System MUST allow users to set one or more reminders on a task that has a due date.
- **FR-021**: Reminders MUST be defined as a time offset before the due date (e.g., 15 minutes, 1 hour, 1 day, 1 week).
- **FR-022**: System MUST generate a reminder event when the reminder time is reached.
- **FR-023**: System MUST automatically cancel pending reminders when a task is completed or deleted.
- **FR-024**: System MUST reject reminder creation on tasks without a due date.

**Event-Driven Architecture — Kafka (Advanced)**
- **FR-025**: System MUST publish domain events to a message broker for: task.created, task.updated, task.completed, task.deleted, reminder.triggered, task.recurring.generated.
- **FR-026**: Each event MUST contain: event type, timestamp, user ID, and relevant entity data.
- **FR-027**: Event publishing MUST NOT block user-facing operations — failures are retried asynchronously.
- **FR-028**: System MUST guarantee at-least-once delivery for published events.

**Distributed Runtime — Dapr (Advanced)**
- **FR-029**: System MUST use Dapr pub/sub building block for publishing and subscribing to events.
- **FR-030**: System MUST use Dapr state management for storing reminder scheduling state.
- **FR-031**: System MUST use Dapr service invocation for inter-service communication if the application is split into microservices.
- **FR-032**: System MUST function with degraded capabilities (no events, no reminders) if Dapr sidecar is unavailable.

### Key Entities

- **Task (extended)**: Existing task entity enhanced with: priority level (enum: urgent/high/medium/low), due date (optional datetime), overdue flag (computed), recurrence rule (optional pattern definition), and tag associations.
- **Tag**: A user-owned label that can be attached to multiple tasks. Key attributes: name (unique per user, 1-50 chars), user ownership. Represents a many-to-many relationship with tasks.
- **Recurrence Rule**: Defines the repeat pattern for a task. Key attributes: frequency type (daily/weekly/monthly/custom), interval, day-of-week selections, day-of-month, and active status.
- **Reminder**: A scheduled notification tied to a task's due date. Key attributes: time offset before due date, scheduled trigger time (computed), fired status, associated task.
- **Domain Event**: A record of a significant action in the system. Key attributes: event type, timestamp, user ID, entity data payload, delivery status.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Users can assign priority and due date to a task within 2 interactions (set and confirm).
- **SC-002**: Search results return matching tasks within 1 second for task lists up to 1,000 items per user.
- **SC-003**: Filtering by any single criterion or combination of criteria returns correct results with 100% accuracy.
- **SC-004**: Sorting produces correctly ordered results for all supported sort fields.
- **SC-005**: Recurring tasks generate the next instance within 5 seconds of the current instance being completed.
- **SC-006**: Reminders fire within 60 seconds of their scheduled time.
- **SC-007**: 100% of task lifecycle events are published to the message broker under normal operating conditions.
- **SC-008**: The system continues serving user requests without degradation when the message broker is temporarily unavailable.
- **SC-009**: All tag operations (add, remove, list, filter) complete within 500 milliseconds.
- **SC-010**: Users can manage up to 50 tags per task and 500 unique tags per user account.
- **SC-011**: Pagination returns consistent results across pages with no duplicates or missing items.
- **SC-012**: Dapr-mediated operations (pub/sub, state, service invocation) add no more than 100ms overhead compared to direct calls.

## Assumptions

- The existing task model (Spec 001) will be extended with new fields rather than replaced.
- JWT authentication (Spec 002) is already in place; all new endpoints are protected.
- The frontend (Spec 003) will be updated to expose new features but frontend changes are out of scope for this spec.
- Kafka will be deployed as a managed service or locally via Docker for development.
- Dapr will be installed as a sidecar alongside the application containers.
- Reminder scheduling will use a background worker or cron-like mechanism checking for due reminders.
- Priority levels are fixed (urgent, high, medium, low) and not user-configurable.
- Tags are plain text labels, not hierarchical.
- Search is keyword-based (not fuzzy/semantic search).
- All timestamps are stored in UTC.

## Out of Scope

- Frontend UI changes for new features (separate spec)
- AI chat agent updates to support new features via natural language (separate spec)
- Email/SMS/push notification delivery for reminders (this spec only generates reminder events)
- Task dependencies or subtask hierarchies
- Shared/collaborative tasks between users
- Task templates
- Recurring task limits or quotas
- Analytics dashboards for task metrics
- Kafka schema registry or Avro serialization (JSON events are sufficient)

## Dependencies

- Existing task CRUD API (Spec 001) must be operational.
- JWT authentication (Spec 002) must be in place for all endpoints.
- Neon Serverless PostgreSQL must support the extended schema.
- Kafka broker must be accessible (local Docker or managed service).
- Dapr runtime must be installed and configured with Kafka pub/sub component.

