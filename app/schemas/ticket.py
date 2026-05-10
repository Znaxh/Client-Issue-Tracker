from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Category, Priority, TicketEventType, TicketStatus


class TicketCreate(BaseModel):
    client_id: uuid.UUID
    title: str = Field(min_length=3, max_length=240)
    description: str | None = None
    category: Category = Category.INCIDENT
    priority: Priority = Priority.P3
    assignee_id: uuid.UUID | None = None
    opened_at: datetime | None = None


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=240)
    description: str | None = None
    category: Category | None = None
    priority: Priority | None = None
    assignee_id: uuid.UUID | None = None


class TicketStatusChange(BaseModel):
    status: TicketStatus
    actor_user_id: uuid.UUID | None = None


class TicketActorPayload(BaseModel):
    actor_user_id: uuid.UUID | None = None
    at: datetime | None = None


class TicketRootCauseAdd(BaseModel):
    root_cause_codes: list[str]
    actor_user_id: uuid.UUID | None = None


class TicketEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: TicketEventType
    old_value: str | None
    new_value: str | None
    actor_user_id: uuid.UUID | None
    event_at: datetime


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    ticket_number: str
    client_id: uuid.UUID
    assignee_id: uuid.UUID | None
    title: str
    description: str | None
    category: Category
    priority: Priority
    status: TicketStatus
    opened_at: datetime
    first_response_at: datetime | None
    resolved_at: datetime | None
    closed_at: datetime | None
    response_due_at: datetime | None
    resolution_due_at: datetime | None
    response_breached: bool
    resolution_breached: bool
    created_at: datetime
    updated_at: datetime
