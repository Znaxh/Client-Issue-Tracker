"""SQLAlchemy ORM models.

`register_all_models()` ensures every model class is imported so that
`Base.metadata` is fully populated before Alembic autogeneration runs.
"""

from __future__ import annotations

from app.models.client import Client
from app.models.root_cause import RootCause
from app.models.sla_policy import SLAPolicy
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_root_cause import TicketRootCause
from app.models.user import User

__all__ = [
    "Client",
    "RootCause",
    "SLAPolicy",
    "Ticket",
    "TicketEvent",
    "TicketRootCause",
    "User",
    "register_all_models",
]


def register_all_models() -> None:
    """No-op kept for explicit import side-effects in alembic env."""

    return None
