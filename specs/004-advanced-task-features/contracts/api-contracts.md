# API Contracts: Advanced Task Features

**Feature**: 004-advanced-task-features
**Date**: 2026-03-06

## Base URL

```
{API_BASE}/api
```

All endpoints require JWT authentication via `Authorization: Bearer <token>` header.

---

## Task Endpoints (Extended)

### POST /api/tasks — Create Task (Extended)

**Request**:
```json
{
  "title": "Weekly standup prep",
  "description": "Prepare agenda for Monday standup",
  "priority": "high",
  "due_date": "2026-03-15T09:00:00Z",
  "tags": ["work", "meetings"],
  "recurrence_rule": {
    "type": "weekly",
    "interval": 1,
    "days_of_week": [1],
    "active": true
  }
}
```

**Response** `201 Created`:
```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "user_id": "user-123",
  "title": "Weekly standup prep",
  "description": "Prepare agenda for Monday standup",
  "completed": false,
  "priority": "high",
  "due_date": "2026-03-15T09:00:00Z",
  "is_overdue": false,
  "tags": ["work", "meetings"],
  "recurrence_rule": {
    "type": "weekly",
    "interval": 1,
    "days_of_week": [1],
    "active": true
  },
  "parent_task_id": null,
  "created_at": "2026-03-06T10:00:00Z",
  "updated_at": "2026-03-06T10:00:00Z"
}
```

**Errors**:
- `400` — Invalid priority value, invalid recurrence rule, invalid tag name
- `401` — Missing or invalid JWT token
- `422` — Validation error (title empty, tag too long, etc.)

---

### GET /api/tasks — List Tasks (with Search, Filter, Sort, Pagination)

**Query Parameters**:

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `q` | string | null | Full-text search across title and description |
| `status` | string | null | Filter: "completed" or "incomplete" |
| `priority` | string | null | Filter: "urgent", "high", "medium", "low" |
| `tag` | string | null | Filter by tag name (repeatable for multiple) |
| `overdue` | boolean | null | Filter: true = overdue only |
| `due_from` | datetime | null | Filter: due date >= value |
| `due_to` | datetime | null | Filter: due date <= value |
| `sort_by` | string | "created_at" | Sort field: created_at, due_date, priority, title, updated_at |
| `sort_order` | string | "desc" | Sort direction: "asc" or "desc" |
| `page` | integer | 1 | Page number (1-based) |
| `page_size` | integer | 20 | Items per page (max 100) |

**Example Request**:
```
GET /api/tasks?priority=high&status=incomplete&sort_by=due_date&sort_order=asc&page=1&page_size=10
```

**Response** `200 OK`:
```json
{
  "tasks": [
    {
      "id": "550e8400-e29b-41d4-a716-446655440000",
      "user_id": "user-123",
      "title": "Weekly standup prep",
      "description": "Prepare agenda",
      "completed": false,
      "priority": "high",
      "due_date": "2026-03-15T09:00:00Z",
      "is_overdue": false,
      "tags": ["work", "meetings"],
      "recurrence_rule": null,
      "parent_task_id": null,
      "created_at": "2026-03-06T10:00:00Z",
      "updated_at": "2026-03-06T10:00:00Z"
    }
  ],
  "total": 42,
  "page": 1,
  "page_size": 10,
  "total_pages": 5
}
```

---

### PUT /api/tasks/{task_id} — Update Task (Extended)

**Request** (partial update — only include fields to change):
```json
{
  "priority": "urgent",
  "due_date": "2026-03-20T17:00:00Z",
  "recurrence_rule": {
    "type": "monthly",
    "day_of_month": 20,
    "active": true
  }
}
```

**Response** `200 OK`: Full TaskResponse object with updated fields.

**Errors**:
- `400` — Invalid priority, invalid recurrence rule
- `404` — Task not found or not owned by user

---

## Tag Endpoints

### POST /api/tasks/{task_id}/tags — Add Tags to Task

**Request**:
```json
{
  "tags": ["work", "important"]
}
```

**Response** `200 OK`:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "tags": ["work", "important", "existing-tag"]
}
```

**Errors**:
- `400` — Invalid tag name (exceeds 50 chars, invalid characters)
- `404` — Task not found
- `409` — Tag already exists on task (silently ignored, returns current tags)

---

### DELETE /api/tasks/{task_id}/tags/{tag_name} — Remove Tag from Task

**Response** `200 OK`:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "tags": ["important"]
}
```

**Errors**:
- `404` — Task not found or tag not found on task

---

### GET /api/tags — List User's Tags

**Response** `200 OK`:
```json
{
  "tags": [
    { "name": "work", "task_count": 12 },
    { "name": "personal", "task_count": 5 },
    { "name": "meetings", "task_count": 3 }
  ],
  "total": 3
}
```

---

## Reminder Endpoints

### POST /api/tasks/{task_id}/reminders — Create Reminder

**Request**:
```json
{
  "offset_minutes": 1440
}
```

Common offset values: 15 (15 min), 60 (1 hour), 1440 (1 day), 10080 (1 week)

**Response** `201 Created`:
```json
{
  "id": "660e8400-e29b-41d4-a716-446655440001",
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "offset_minutes": 1440,
  "trigger_at": "2026-03-14T09:00:00Z",
  "fired": false,
  "created_at": "2026-03-06T10:00:00Z"
}
```

**Errors**:
- `400` — Task has no due date, offset_minutes <= 0
- `404` — Task not found

---

### GET /api/tasks/{task_id}/reminders — List Reminders for Task

**Response** `200 OK`:
```json
{
  "reminders": [
    {
      "id": "660e8400-e29b-41d4-a716-446655440001",
      "task_id": "550e8400-e29b-41d4-a716-446655440000",
      "offset_minutes": 1440,
      "trigger_at": "2026-03-14T09:00:00Z",
      "fired": false,
      "created_at": "2026-03-06T10:00:00Z"
    }
  ]
}
```

---

### DELETE /api/tasks/{task_id}/reminders/{reminder_id} — Delete Reminder

**Response** `204 No Content`

**Errors**:
- `404` — Reminder not found or not owned by user

---

## Event Schema (Kafka/Dapr Pub/Sub)

### Event Envelope

All events published to Kafka/Dapr follow this envelope:

```json
{
  "id": "770e8400-e29b-41d4-a716-446655440002",
  "type": "task.created",
  "source": "todo-backend",
  "time": "2026-03-06T10:00:00Z",
  "user_id": "user-123",
  "data": { ... }
}
```

### Event Types and Topics

| Event Type | Kafka Topic | Trigger |
|------------|-------------|---------|
| `task.created` | `task-events` | Task created |
| `task.updated` | `task-events` | Task fields updated |
| `task.completed` | `task-events` | Task marked complete |
| `task.deleted` | `task-events` | Task deleted |
| `task.recurring.generated` | `task-events` | New recurring instance created |
| `reminder.triggered` | `reminder-events` | Reminder time reached |

### Event Data Payloads

**task.created / task.updated**:
```json
{
  "task_id": "550e8400-...",
  "title": "Weekly standup prep",
  "priority": "high",
  "due_date": "2026-03-15T09:00:00Z",
  "completed": false,
  "tags": ["work"]
}
```

**task.completed**:
```json
{
  "task_id": "550e8400-...",
  "title": "Weekly standup prep",
  "completed_at": "2026-03-15T08:30:00Z"
}
```

**task.deleted**:
```json
{
  "task_id": "550e8400-...",
  "title": "Weekly standup prep"
}
```

**reminder.triggered**:
```json
{
  "reminder_id": "660e8400-...",
  "task_id": "550e8400-...",
  "task_title": "Weekly standup prep",
  "due_date": "2026-03-15T09:00:00Z",
  "offset_minutes": 1440
}
```

---

## Dapr Component Configurations

### Pub/Sub Component (Kafka)

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: task-pubsub
spec:
  type: pubsub.kafka
  version: v1
  metadata:
    - name: brokers
      value: "localhost:9092"
    - name: authType
      value: "none"
```

### State Store Component

```yaml
apiVersion: dapr.io/v1alpha1
kind: Component
metadata:
  name: reminder-statestore
spec:
  type: state.postgresql
  version: v1
  metadata:
    - name: connectionString
      value: "${DATABASE_URL}"
```

---

## Error Response Format

All error responses follow a consistent format:

```json
{
  "detail": "Task not found",
  "status_code": 404,
  "error_code": "TASK_NOT_FOUND"
}
```

### Error Codes

| Code | HTTP | Description |
|------|------|-------------|
| `VALIDATION_ERROR` | 400 | Request body fails validation |
| `INVALID_PRIORITY` | 400 | Priority not in allowed values |
| `INVALID_TAG_NAME` | 400 | Tag name fails regex validation |
| `REMINDER_NO_DUE_DATE` | 400 | Cannot set reminder without due date |
| `INVALID_RECURRENCE` | 400 | Recurrence rule validation failed |
| `UNAUTHORIZED` | 401 | Missing or invalid JWT |
| `FORBIDDEN` | 403 | Valid JWT but wrong user |
| `TASK_NOT_FOUND` | 404 | Task does not exist or wrong user |
| `TAG_NOT_FOUND` | 404 | Tag not found on task |
| `REMINDER_NOT_FOUND` | 404 | Reminder does not exist |
| `INTERNAL_ERROR` | 500 | Unexpected server error |
