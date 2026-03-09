"""
Migration 004: Add advanced task features.

Adds priority, due_date, recurrence_rule, parent_task_id to tasks table.
Creates tags, task_tags, reminders, and domain_events tables.
"""

import asyncio
import os

from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

load_dotenv()

UP_SQL = """
-- Add new columns to tasks
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS priority VARCHAR(10) NOT NULL DEFAULT 'medium';
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS due_date TIMESTAMP WITH TIME ZONE;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS recurrence_rule JSONB;
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS parent_task_id UUID REFERENCES tasks(id) ON DELETE SET NULL;

CREATE INDEX IF NOT EXISTS ix_tasks_priority ON tasks(user_id, priority);
CREATE INDEX IF NOT EXISTS ix_tasks_due_date ON tasks(user_id, due_date);
CREATE INDEX IF NOT EXISTS ix_tasks_completed ON tasks(user_id, completed);

-- Full-text search
ALTER TABLE tasks ADD COLUMN IF NOT EXISTS search_vector tsvector
    GENERATED ALWAYS AS (to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))) STORED;
CREATE INDEX IF NOT EXISTS ix_tasks_search ON tasks USING GIN(search_vector);

-- Tags
CREATE TABLE IF NOT EXISTS tags (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id VARCHAR NOT NULL,
    name VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_tags_user_name UNIQUE(user_id, name)
);
CREATE INDEX IF NOT EXISTS ix_tags_user_id ON tags(user_id);

-- Task-Tag junction
CREATE TABLE IF NOT EXISTS task_tags (
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tag_id UUID NOT NULL REFERENCES tags(id) ON DELETE CASCADE,
    PRIMARY KEY (task_id, tag_id)
);

-- Reminders
CREATE TABLE IF NOT EXISTS reminders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id UUID NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    user_id VARCHAR NOT NULL,
    offset_minutes INTEGER NOT NULL,
    trigger_at TIMESTAMP WITH TIME ZONE NOT NULL,
    fired BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_reminders_trigger ON reminders(trigger_at, fired);
CREATE INDEX IF NOT EXISTS ix_reminders_task ON reminders(task_id);
CREATE INDEX IF NOT EXISTS ix_reminders_user ON reminders(user_id);

-- Domain Events (outbox)
CREATE TABLE IF NOT EXISTS domain_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_type VARCHAR(50) NOT NULL,
    user_id VARCHAR NOT NULL,
    entity_id UUID NOT NULL,
    payload JSONB NOT NULL,
    published BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_events_published ON domain_events(published, created_at);
"""

DOWN_SQL = """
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
"""


async def migrate_up():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not set")
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        await conn.execute(text(UP_SQL))
    await engine.dispose()
    print("Migration 004 applied successfully.")


async def migrate_down():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL not set")
    engine = create_async_engine(database_url)
    async with engine.begin() as conn:
        await conn.execute(text(DOWN_SQL))
    await engine.dispose()
    print("Migration 004 rolled back successfully.")


if __name__ == "__main__":
    asyncio.run(migrate_up())
