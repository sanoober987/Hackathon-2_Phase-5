"""TaskTag junction table SQLModel definition."""

from uuid import UUID

from sqlmodel import Field, SQLModel


class TaskTag(SQLModel, table=True):
    __tablename__ = "task_tags"

    task_id: UUID = Field(foreign_key="tasks.id", primary_key=True)
    tag_id: UUID = Field(foreign_key="tags.id", primary_key=True)
