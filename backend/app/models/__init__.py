"""
Database models package.

All models MUST be imported here so SQLAlchemy registers their tables
in metadata before create_all() runs.
"""

from app.models.task import Task
from app.models.user import User
from app.models.tag import Tag
from app.models.task_tag import TaskTag
from app.models.reminder import Reminder
from app.models.domain_event import DomainEvent
from app.models.conversation import Conversation
from app.models.message import Message

__all__ = [
    "Task",
    "User",
    "Tag",
    "TaskTag",
    "Reminder",
    "DomainEvent",
    "Conversation",
    "Message",
]
