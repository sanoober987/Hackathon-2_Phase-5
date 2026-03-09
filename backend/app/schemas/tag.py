"""Pydantic schemas for Tag API."""

import re
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

TAG_NAME_REGEX = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,49}$")


class TagCreate(BaseModel):
    """Schema for adding tags to a task."""
    tags: list[str] = Field(..., min_length=1)

    @field_validator("tags")
    @classmethod
    def validate_tag_names(cls, v: list[str]) -> list[str]:
        for name in v:
            if not TAG_NAME_REGEX.match(name):
                raise ValueError(
                    f"Invalid tag name '{name}'. Must be 1-50 chars, alphanumeric with hyphens and underscores."
                )
        return v


class TagResponse(BaseModel):
    """Response after modifying tags on a task."""
    task_id: UUID
    tags: list[str]


class TagListItem(BaseModel):
    """A single tag with its usage count."""
    name: str
    task_count: int


class TagListResponse(BaseModel):
    """Response for listing all user tags."""
    tags: list[TagListItem]
    total: int
