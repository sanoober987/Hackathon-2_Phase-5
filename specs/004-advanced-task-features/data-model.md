# Data Model: Advanced Task Features with Event-Driven Architecture

**Feature**: 004-advanced-task-features
**Date**: 2026-03-06
**Status**: Draft

## Entity Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Task (extended)                          │
├─────────────────────────────────────────────────────────────┤
│ id: UUID (PK)                                               │
│ user_id: String (indexed, NOT NULL)                         │
│ title: String(255) (NOT NULL)                               │
│ description: String(2000) (nullable)                        │
│ completed: Boolean (default: false)                         │
│ priority: String (default: "medium")  ← NEW                │
│ due_date: DateTime (nullable)         ← NEW                │
│ recurrence_rule: JSON (nullable)      ← NEW                │
│ parent_task_id: UUID (nullable, FK)   ← NEW                │
│ created_at: DateTime (auto, UTC)                            │
│ updated_at: DateTime (auto, UTC)                            │
└──────────┬──────────────────────────────────────────────────┘
           │ 1:N                    1:N │
           ▼                            ▼
┌──────────────────┐          ┌──────────────────────┐
│   task_tags      │          │     Reminder         │
│   (junction)     │          ├──────────────────────┤
├──────────────────┤          │ id: UUID (PK)        │
│ task_id: UUID FK │          │ task_id: UUID (FK)   │
│ tag_id: UUID FK  │          │ user_id: String      │
│ (composite PK)   │          │ offset_minutes: Int  │
└────────┬─────────┘          │ trigger_at: DateTime │
         │ N:1                │ fired: Boolean       │
         ▼                    │ created_at: DateTime │
┌──────────────────┐          └──────────────────────┘
│      Tag         │
├──────────────────┤
│ id: UUID (PK)    │
│ user_id: String  │
│ name: String(50) │
│ (unique: user_id │
│  + name)         │
│ created_at: DT   │
└──────────────────┘

┌──────────────────────────────────────────┐
│            DomainEvent                    │
├──────────────────────────────────────────┤
│ id: UUID (PK)                            │
│ event_type: String (NOT NULL)            │
│ user_id: String (NOT NULL)               │
│ entity_id: UUID (NOT NULL)               │
│ payload: JSON (NOT NULL)                 │
│ published: Boolean (default: false)      │
│ created_at: DateTime (auto, UTC)         │
└──────────────────────────────────────────┘
```

## Entities

### Task (Extended)

Existing task entity from Spec 001, extended with priority, due date, recurrence, and tag associations.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, default uuid4 | Unique task identifier |
| `user_id` | String | NOT NULL, indexed | Owner of the task |
| `title` | String(255) | NOT NULL | Task title (required) |
| `description` | String(2000) | nullable | Optional task details |
| `completed` | Boolean | default false | Completion status |
| `priority` | String(10) | NOT NULL, default "medium" | Priority level: urgent, high, medium, low |
| `due_date` | DateTime(tz) | nullable | Optional due date (UTC) |
| `recurrence_rule` | JSON | nullable | Recurrence pattern definition |
| `parent_task_id` | UUID | nullable, FK → tasks.id | Links recurring instance to parent |
| `created_at` | DateTime(tz) | auto, UTC | Creation timestamp |
| `updated_at` | DateTime(tz) | auto on update, UTC | Last modification timestamp |

#### Priority Enum Values

| Value | Sort Order | Description |
|-------|-----------|-------------|
| `urgent` | 1 | Requires immediate attention |
| `high` | 2 | Important, should be done soon |
| `medium` | 3 | Normal priority (default) |
| `low` | 4 | Can be deferred |

#### Recurrence Rule JSON Schema

```json
{
  "type": "daily | weekly | monthly | custom",
  "interval": 1,
  "days_of_week": [1, 3, 5],
  "day_of_month": 15,
  "active": true
}
```

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `type` | String | Yes | Frequency: daily, weekly, monthly, custom |
| `interval` | Integer | No (default 1) | Repeat every N units |
| `days_of_week` | Integer[] | Weekly only | ISO days: 1=Mon, 7=Sun |
| `day_of_month` | Integer | Monthly only | Day of month (1-31) |
| `active` | Boolean | Yes | Whether recurrence is active |

#### SQLModel Definition (Extended Fields)

```python
from datetime import datetime, timezone
from typing import Optional
from uuid import UUID, uuid4
from sqlalchemy import DateTime, JSON
from sqlmodel import Field, SQLModel

class Task(SQLModel, table=True):
    __tablename__ = "tasks"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: str = Field(index=True, nullable=False)
    title: str = Field(max_length=255, nullable=False)
    description: Optional[str] = Field(default=None, max_length=2000)
    completed: bool = Field(default=False)
    priority: str = Field(default="medium", max_length=10, nullable=False)
    due_date: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=True),
    )
    recurrence_rule: Optional[dict] = Field(default=None, sa_type=JSON)
    parent_task_id: Optional[UUID] = Field(
        default=None,
        foreign_key="tasks.id",
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )
```

---

### Tag

A user-scoped label for categorizing tasks.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, default uuid4 | Unique tag identifier |
| `user_id` | String | NOT NULL, indexed | Owner of the tag |
| `name` | String(50) | NOT NULL | Tag display name |
| `created_at` | DateTime(tz) | auto, UTC | Creation timestamp |

**Unique Constraint**: (`user_id`, `name`) — each user can have only one tag with a given name.

#### SQLModel Definition

```python
class Tag(SQLModel, table=True):
    __tablename__ = "tags"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    user_id: str = Field(index=True, nullable=False)
    name: str = Field(max_length=50, nullable=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )

    class Config:
        table_args = (
            UniqueConstraint("user_id", "name", name="uq_tags_user_name"),
        )
```

---

### TaskTag (Junction Table)

Many-to-many relationship between tasks and tags.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `task_id` | UUID | PK, FK → tasks.id | Task reference |
| `tag_id` | UUID | PK, FK → tags.id | Tag reference |

#### SQLModel Definition

```python
class TaskTag(SQLModel, table=True):
    __tablename__ = "task_tags"

    task_id: UUID = Field(foreign_key="tasks.id", primary_key=True)
    tag_id: UUID = Field(foreign_key="tags.id", primary_key=True)
```

---

### Reminder

A scheduled notification tied to a task's due date.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, default uuid4 | Unique reminder identifier |
| `task_id` | UUID | FK → tasks.id, NOT NULL | Associated task |
| `user_id` | String | NOT NULL, indexed | Owner (denormalized for query efficiency) |
| `offset_minutes` | Integer | NOT NULL | Minutes before due date |
| `trigger_at` | DateTime(tz) | NOT NULL, indexed | Computed: due_date - offset |
| `fired` | Boolean | default false | Whether reminder has been triggered |
| `created_at` | DateTime(tz) | auto, UTC | Creation timestamp |

#### SQLModel Definition

```python
class Reminder(SQLModel, table=True):
    __tablename__ = "reminders"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    task_id: UUID = Field(foreign_key="tasks.id", nullable=False)
    user_id: str = Field(index=True, nullable=False)
    offset_minutes: int = Field(nullable=False)
    trigger_at: datetime = Field(
        nullable=False,
        sa_type=DateTime(timezone=True),
        index=True,
    )
    fired: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )
```

---

### DomainEvent (Outbox Table)

Records domain events for publishing to Kafka via Dapr.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| `id` | UUID | PK, default uuid4 | Unique event identifier |
| `event_type` | String(50) | NOT NULL | Event type (e.g., "task.created") |
| `user_id` | String | NOT NULL | Associated user |
| `entity_id` | UUID | NOT NULL | ID of the affected entity |
| `payload` | JSON | NOT NULL | Full event data |
| `published` | Boolean | default false | Whether event has been published |
| `created_at` | DateTime(tz) | auto, UTC | Event timestamp |

#### SQLModel Definition

```python
class DomainEvent(SQLModel, table=True):
    __tablename__ = "domain_events"

    id: UUID = Field(default_factory=uuid4, primary_key=True)
    event_type: str = Field(max_length=50, nullable=False)
    user_id: str = Field(nullable=False)
    entity_id: UUID = Field(nullable=False)
    payload: dict = Field(sa_type=JSON, nullable=False)
    published: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        sa_type=DateTime(timezone=True),
    )
```

---

## Indexes

| Table | Index Name | Columns | Type | Purpose |
|-------|-----------|---------|------|---------|
| tasks | `ix_tasks_user_id` | user_id | B-tree | Existing: fast user task lookups |
| tasks | `ix_tasks_priority` | user_id, priority | B-tree | Filter tasks by priority |
| tasks | `ix_tasks_due_date` | user_id, due_date | B-tree | Filter/sort by due date |
| tasks | `ix_tasks_completed` | user_id, completed | B-tree | Filter by completion status |
| tasks | `ix_tasks_search` | title, description | GIN (tsvector) | Full-text search |
| tags | `uq_tags_user_name` | user_id, name | Unique | Prevent duplicate tag names per user |
| task_tags | PK | task_id, tag_id | Primary | Junction table |
| reminders | `ix_reminders_trigger` | trigger_at, fired | B-tree | Poll for due reminders |
| reminders | `ix_reminders_task` | task_id | B-tree | Find reminders for a task |
| domain_events | `ix_events_published` | published, created_at | B-tree | Outbox polling |

## Database Migrations

### Migration 004_add_advanced_task_features

```sql
-- Up: Add priority, due_date, recurrence to tasks
ALTER TABLE tasks ADD COLUMN priority VARCHAR(10) NOT NULL DEFAULT 'medium';
ALTER TABLE tasks ADD COLUMN due_date TIMESTAMP WITH TIME ZONE;
ALTER TABLE tasks ADD COLUMN recurrence_rule JSONB;
ALTER TABLE tasks ADD COLUMN parent_task_id UUID REFERENCES tasks(id) ON DELETE SET NULL;

CREATE INDEX ix_tasks_priority ON tasks(user_id, priority);
CREATE INDEX ix_tasks_due_date ON tasks(user_id, due_date);
CREATE INDEX ix_tasks_completed ON tasks(user_id, completed);

-- Full-text search index
ALTER TABLE tasks ADD COLUMN search_vector tsvector
    GENERATED ALWAYS AS (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))) STORED;
CREATE INDEX ix_tasks_search ON tasks USING GIN(search_vector);

-- Tags
CREATE TABLE tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR NOT NULL,
    name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_tags_user_name UNIQUE(user_id, name)
);
CREATE INDEX ix_tags_user_id ON tags(user_id);

-- Task-Tag junction
CREATE TABLE task_tags (
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);

-- Reminders
CREATE TABLE reminders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id VARCHAR NOT NULL,
    offset_minutes INTEGER NOT NULL,
    trigger_at TIMESTAMP WITH TIME ZONE NOT NULL,
    fired BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_reminders_trigger ON reminders(trigger_at, fired);
CREATE INDEX ix_reminders_task ON reminders(task_id);
CREATE INDEX ix_reminders_user ON reminders(user_id);

-- Domain Events (outbox)
CREATE TABLE domain_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type VARCHAR(50) NOT NULL,
    user_id VARCHAR NOT NULL,
    entity_id UUID NOT NULL,
    payload JSONB NOT NULL,
    published BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX ix_events_published ON domain_events(published, created_at);

-- Down
DROP TABLE IF EXISTS domain_events;
DROP TABLE IF EXISTS reminders;
DROP TABLE IF EXISTS task_tags;
DROP TABLE IF EXISTS tags;
ALTER TABLE tasks DROP COLUMN IF EXISTS search_vector;
ALTER TABLE tasks DROP COLUMN IF EXISTS parent_task_id;
ALTER TABLE tasks DROP COLUMN IF EXISTS recurrence_rule;
ALTER TABLE tasks DROP COLUMN IF EXISTS due_date;
ALTER TABLE tasks DROP COLUMN IF EXISTS priority;
DROP INDEX IF EXISTS ix_tasks_priority;
DROP INDEX IF EXISTS ix_tasks_due_date;
DROP INDEX IF EXISTS ix_tasks_completed;
```

## Request/Response Schemas

### TaskCreate (Extended)

```python
class TaskCreate(SQLModel):
    title: str = Field(min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: str = Field(default="medium")  # urgent, high, medium, low
    due_date: Optional[datetime] = None
    tags: Optional[list[str]] = None  # Tag names to attach
    recurrence_rule: Optional[RecurrenceRuleSchema] = None
```

### TaskUpdate (Extended)

```python
class TaskUpdate(SQLModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[str] = None
    due_date: Optional[datetime] = None
    recurrence_rule: Optional[RecurrenceRuleSchema] = None
```

### TaskResponse (Extended)

```python
class TaskResponse(SQLModel):
    id: UUID
    user_id: str
    title: str
    description: Optional[str]
    completed: bool
    priority: str
    due_date: Optional[datetime]
    is_overdue: bool  # Computed
    tags: list[str]  # Tag names
    recurrence_rule: Optional[dict]
    parent_task_id: Optional[UUID]
    created_at: datetime
    updated_at: datetime
```

### TaskListResponse (Paginated)

```python
class TaskListResponse(SQLModel):
    tasks: list[TaskResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
```

### ReminderCreate

```python
class ReminderCreate(SQLModel):
    offset_minutes: int  # 15, 60, 1440 (1 day), 10080 (1 week)
```

### ReminderResponse

```python
class ReminderResponse(SQLModel):
    id: UUID
    task_id: UUID
    offset_minutes: int
    trigger_at: datetime
    fired: bool
    created_at: datetime
```

## Validation Rules

### Priority
- Must be one of: "urgent", "high", "medium", "low"
- Default: "medium"
- Case-insensitive on input, stored lowercase

### Due Date
- Must be a valid ISO 8601 datetime
- Stored as TIMESTAMPTZ (UTC)
- NULL means no due date

### Tags
- Name: 1-50 characters
- Allowed characters: alphanumeric, hyphens, underscores
- Regex: `^[a-zA-Z0-9][a-zA-Z0-9_-]{0,49}$`
- Max 50 tags per task
- Max 500 unique tags per user

### Recurrence Rule
- `type` must be one of: daily, weekly, monthly, custom
- `interval` must be >= 1
- `days_of_week` values must be 1-7 (ISO weekday)
- `day_of_month` must be 1-31
- `active` must be boolean

### Reminders
- `offset_minutes` must be > 0
- Task must have a non-null due_date
- `trigger_at` computed as: due_date - offset_minutes

## Query Patterns

### Filter Tasks (Combined)
```sql
SELECT t.*, array_agg(tg.name) as tags
FROM tasks t
LEFT JOIN task_tags tt ON t.id = tt.task_id
LEFT JOIN tags tg ON tt.tag_id = tg.id
WHERE t.user_id = :user_id
  AND (:priority IS NULL OR t.priority = :priority)
  AND (:completed IS NULL OR t.completed = :completed)
  AND (:tag IS NULL OR tg.name = :tag)
  AND (:overdue IS NULL OR (t.due_date < NOW() AND t.completed = false))
  AND (:due_from IS NULL OR t.due_date >= :due_from)
  AND (:due_to IS NULL OR t.due_date <= :due_to)
GROUP BY t.id
ORDER BY :sort_field :sort_direction
LIMIT :page_size OFFSET :offset;
```

### Full-Text Search
```sql
SELECT t.* FROM tasks t
WHERE t.user_id = :user_id
  AND t.search_vector @@ plainto_tsquery('english', :query)
ORDER BY ts_rank(t.search_vector, plainto_tsquery('english', :query)) DESC;
```

### Poll Due Reminders
```sql
SELECT r.* FROM reminders r
WHERE r.trigger_at <= NOW()
  AND r.fired = FALSE
ORDER BY r.trigger_at ASC
LIMIT 100;
```

### Outbox: Unpublished Events
```sql
SELECT * FROM domain_events
WHERE published = FALSE
ORDER BY created_at ASC
LIMIT 50;
```
