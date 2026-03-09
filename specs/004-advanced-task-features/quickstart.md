# Quickstart: Advanced Task Features with Event-Driven Architecture

**Feature**: 004-advanced-task-features
**Date**: 2026-03-06

## Prerequisites

- Python 3.12+ installed
- Node.js 18+ installed
- Docker and Docker Compose installed
- Neon PostgreSQL database provisioned (or local PostgreSQL)
- Existing backend and frontend from Specs 001-003 running

## Environment Setup

### 1. Additional Environment Variables

Add to `backend/.env`:

```bash
# Kafka (for event-driven architecture)
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_ENABLED=true

# Dapr
DAPR_HTTP_PORT=3500
DAPR_ENABLED=true
DAPR_PUBSUB_NAME=task-pubsub
DAPR_STATE_STORE_NAME=reminder-statestore

# Reminder Worker
REMINDER_POLL_INTERVAL_SECONDS=30
REMINDER_BATCH_SIZE=100
```

### 2. Start Kafka (Local Development)

```bash
# Using Docker Compose
docker compose -f docker-compose.kafka.yml up -d
```

Minimal `docker-compose.kafka.yml`:

```yaml
version: '3.8'
services:
  zookeeper:
    image: confluentinc/cp-zookeeper:7.5.0
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
    ports:
      - "2181:2181"

  kafka:
    image: confluentinc/cp-kafka:7.5.0
    depends_on:
      - zookeeper
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://localhost:9092
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
    ports:
      - "9092:9092"
```

### 3. Install Dapr CLI

```bash
# Linux/macOS
wget -q https://raw.githubusercontent.com/dapr/cli/master/install/install.sh -O - | /bin/bash

# Initialize Dapr
dapr init
```

### 4. Dapr Component Files

Create `components/` directory in project root:

```bash
mkdir -p components
```

See `contracts/api-contracts.md` for component YAML definitions.

### 5. Install New Python Dependencies

```bash
cd backend
pip install aiokafka dapr dapr-ext-fastapi
pip freeze > requirements.txt
```

### 6. Run Database Migration

```bash
# Apply the migration for new tables and columns
python -m app.migrations.004_add_advanced_task_features
```

### 7. Start the Application

**Without Dapr** (development/testing):
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

**With Dapr** (full stack):
```bash
dapr run --app-id todo-backend --app-port 8000 --dapr-http-port 3500 --resources-path ./components -- uvicorn app.main:app --port 8000
```

## Verification Steps

### 1. Test Priority and Due Date

```bash
# Create task with priority and due date
curl -X POST http://localhost:8000/api/tasks \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Test task", "priority": "high", "due_date": "2026-03-15T09:00:00Z"}'
```

### 2. Test Tags

```bash
# Add tags to a task
curl -X POST http://localhost:8000/api/tasks/<task_id>/tags \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"tags": ["work", "important"]}'

# List all tags
curl http://localhost:8000/api/tags \
  -H "Authorization: Bearer <token>"
```

### 3. Test Search and Filter

```bash
# Search tasks
curl "http://localhost:8000/api/tasks?q=meeting&priority=high&sort_by=due_date&sort_order=asc" \
  -H "Authorization: Bearer <token>"
```

### 4. Test Reminders

```bash
# Create reminder (1 day before)
curl -X POST http://localhost:8000/api/tasks/<task_id>/reminders \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"offset_minutes": 1440}'
```

### 5. Verify Kafka Events

```bash
# Consume events from task-events topic
docker exec -it kafka kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic task-events \
  --from-beginning
```

## Development Workflow

1. Start Kafka and Zookeeper via Docker Compose
2. Start backend with Dapr sidecar (or without for basic testing)
3. Run existing tests to verify no regressions
4. Implement features in priority order: P1 → P2 → P3
5. Run new tests after each feature implementation
