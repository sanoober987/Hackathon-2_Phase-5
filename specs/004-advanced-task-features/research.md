# Research: Advanced Task Features with Event-Driven Architecture

**Feature**: 004-advanced-task-features
**Date**: 2026-03-06
**Status**: Complete

## R1: Task Priority and Due Date Storage Strategy

**Decision**: Extend existing Task model with `priority` enum column and `due_date` nullable datetime column.

**Rationale**: Adding columns to the existing `tasks` table is the simplest approach. Priority is a fixed 4-level enum (urgent, high, medium, low), which maps well to a PostgreSQL enum type or a varchar with check constraint. Due date is a nullable TIMESTAMPTZ column — tasks without due dates simply have NULL.

**Alternatives considered**:
- Separate `task_metadata` table: Rejected — adds unnecessary join complexity for frequently accessed fields.
- JSON column for extensible properties: Rejected — loses type safety and indexing capability for priority/due_date which are queried heavily (filter, sort).
- Integer priority (1-4): Considered but string enum is more readable in API responses and database queries.

## R2: Tag Storage — Many-to-Many Pattern

**Decision**: Implement tags as a separate `tags` table with a `task_tags` junction table for many-to-many relationship. Tags are scoped per user.

**Rationale**: A junction table supports:
- Multiple tags per task (no limit on the data model)
- Reuse of tag names across tasks (e.g., "work" tag on many tasks)
- Efficient querying: filter tasks by tag via JOIN, list all user tags via DISTINCT
- Tag uniqueness enforced per user (same tag name can exist for different users)

**Alternatives considered**:
- Array column on task table (`tags TEXT[]`): PostgreSQL supports this but makes querying across tags (e.g., "find all tasks with tag X") require `ANY()` operator and GIN index. Simpler but less flexible for tag management (listing all tags, renaming tags).
- Comma-separated string: Rejected — no referential integrity, complex parsing, poor query performance.
- Tag entity with UUID: Considered but tags are simple strings; a lightweight table with composite key is sufficient.

## R3: Recurrence Rule Representation

**Decision**: Store recurrence rules as a JSON column on the Task model with a defined schema: `{type: "daily"|"weekly"|"monthly"|"custom", interval: number, days_of_week: number[], day_of_month: number, active: boolean}`.

**Rationale**: Recurrence rules have variable structure (weekly needs day-of-week, monthly needs day-of-month, custom needs interval). JSON provides schema flexibility within a single column. The application layer validates the JSON structure using Pydantic models.

**Alternatives considered**:
- Separate `recurrence_rules` table with typed columns: Adds a join for every task query. Since recurrence is an attribute of a task (1:1), embedding is simpler.
- iCalendar RRULE string: Standard format but requires parsing library. Overkill for 4 recurrence types.
- Separate columns per recurrence field: Too many nullable columns (day_of_week, day_of_month, interval, etc.) leading to sparse data.

## R4: Reminder Scheduling Architecture

**Decision**: Store reminders in a dedicated `reminders` table. A background worker (async task or cron job) polls for due reminders every 30 seconds and publishes `reminder.triggered` events.

**Rationale**: Reminders need to fire at specific times independent of user requests. A polling-based background worker is the simplest reliable approach. Reminders are stored with a computed `trigger_at` timestamp (due_date - offset), making the poll query efficient: `SELECT * FROM reminders WHERE trigger_at <= NOW() AND fired = FALSE`.

**Alternatives considered**:
- Celery with Redis broker: Adds Redis dependency. The existing stack doesn't use Celery; introducing it adds complexity.
- APScheduler: Good for in-process scheduling but doesn't survive restarts. Database-backed polling is more resilient.
- Dapr cron binding: Possible but couples reminder logic tightly to Dapr. The polling worker can publish events through Dapr when available, or directly to Kafka as fallback.

## R5: Full-Text Search Implementation

**Decision**: Use PostgreSQL `ILIKE` for search with GIN index on `tsvector` for performance at scale.

**Rationale**: For task lists up to 1,000 per user, `ILIKE '%keyword%'` is adequate. For larger datasets, PostgreSQL's built-in `tsvector`/`tsquery` full-text search provides indexed performance without external dependencies (Elasticsearch, Typesense).

**Alternatives considered**:
- PostgreSQL trigram index (`pg_trgm`): Good for fuzzy matching but adds extension dependency. Spec explicitly states keyword-based search, not fuzzy.
- External search engine (Elasticsearch): Overkill for per-user task search. Adds operational complexity.
- Application-level filtering: Too slow for large datasets; moves filtering from database to Python.

## R6: Kafka Integration Pattern

**Decision**: Implement an event publisher service that publishes JSON events to Kafka topics. Use topic-per-event-type pattern: `task.created`, `task.updated`, `task.completed`, `task.deleted`, `reminder.triggered`, `task.recurring.generated`.

**Rationale**: Topic-per-type allows consumers to subscribe only to events they care about. JSON serialization is simple and human-readable. At-least-once delivery is achieved via Kafka's default producer acks.

**Alternatives considered**:
- Single topic with event type header: Simpler topic management but forces consumers to filter events. Less idiomatic Kafka.
- Avro with Schema Registry: Type-safe but adds Schema Registry dependency. JSON is sufficient for this scale.
- Outbox pattern with CDC: Guarantees exactly-once but requires Debezium/CDC setup. At-least-once with idempotent consumers is acceptable.

## R7: Dapr Integration Strategy

**Decision**: Use Dapr sidecar for pub/sub (Kafka), state management (reminder state), and service invocation. Configure via Dapr component YAML files. Application communicates with Dapr via HTTP/gRPC sidecar API.

**Rationale**: Dapr abstracts infrastructure from application code. The backend publishes events via Dapr pub/sub API instead of directly to Kafka. This makes the system portable — swapping Kafka for another broker requires only a component config change, not code changes.

**Alternatives considered**:
- Direct Kafka client (aiokafka): Tighter coupling to Kafka. If we add Dapr anyway, using its pub/sub abstraction is more consistent.
- Dapr SDK for Python: The Dapr Python SDK provides a client library. However, the HTTP API is simpler and has no additional dependency.
- Skip Dapr for initial implementation: Possible, but the spec explicitly requires Dapr. We'll implement with graceful degradation so the app works without Dapr.

## R8: Pagination Strategy

**Decision**: Use offset-based pagination with `page` and `page_size` parameters. Default page size 20, max 100.

**Rationale**: Offset pagination is simple to implement and well-understood by frontend developers. For task lists (typically < 10,000 per user), offset performance is acceptable. Cursor-based pagination adds complexity without meaningful benefit at this scale.

**Alternatives considered**:
- Cursor-based (keyset) pagination: Better for very large datasets but adds complexity. Task IDs are UUIDs which don't sort naturally.
- No pagination (load all): Doesn't scale. Even 100 tasks is manageable but 10,000 is not.

## R9: Graceful Degradation Pattern

**Decision**: Implement a circuit breaker pattern for Dapr and Kafka operations. If the sidecar or broker is unavailable, events are logged but not published, and user operations continue normally.

**Rationale**: User-facing operations (CRUD, search, filter) must never be blocked by infrastructure failures. Events and reminders are "best effort" — they enhance the system but are not critical path.

**Alternatives considered**:
- Local queue with retry: More complex but guarantees eventual delivery. Could be added later.
- Fail-fast with error to user: Rejected — event publishing failures should be invisible to users.
