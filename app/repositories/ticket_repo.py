from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, selectinload

from app.models.root_cause import RootCause
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_root_cause import TicketRootCause


class TicketRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, ticket: Ticket) -> Ticket:
        self.db.add(ticket)
        self.db.flush()
        return ticket

    def get(self, ticket_id: uuid.UUID) -> Ticket | None:
        stmt = (
            select(Ticket)
            .where(Ticket.id == ticket_id)
            .options(selectinload(Ticket.events), selectinload(Ticket.root_cause_links))
        )
        return self.db.scalar(stmt)

    def get_by_number(self, ticket_number: str) -> Ticket | None:
        return self.db.scalar(select(Ticket).where(Ticket.ticket_number == ticket_number))

    def list(
        self,
        *,
        status: str | None = None,
        priority: str | None = None,
        client_id: uuid.UUID | None = None,
        assignee_id: uuid.UUID | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> tuple[list[Ticket], int]:
        stmt: Select[tuple[Ticket]] = select(Ticket)
        count_stmt = select(func.count()).select_from(Ticket)
        if status:
            stmt = stmt.where(Ticket.status == status)
            count_stmt = count_stmt.where(Ticket.status == status)
        if priority:
            stmt = stmt.where(Ticket.priority == priority)
            count_stmt = count_stmt.where(Ticket.priority == priority)
        if client_id:
            stmt = stmt.where(Ticket.client_id == client_id)
            count_stmt = count_stmt.where(Ticket.client_id == client_id)
        if assignee_id:
            stmt = stmt.where(Ticket.assignee_id == assignee_id)
            count_stmt = count_stmt.where(Ticket.assignee_id == assignee_id)
        if date_from:
            stmt = stmt.where(Ticket.opened_at >= date_from)
            count_stmt = count_stmt.where(Ticket.opened_at >= date_from)
        if date_to:
            stmt = stmt.where(Ticket.opened_at <= date_to)
            count_stmt = count_stmt.where(Ticket.opened_at <= date_to)

        stmt = (
            stmt.order_by(Ticket.opened_at.desc()).offset((page - 1) * page_size).limit(page_size)
        )
        items = list(self.db.scalars(stmt).all())
        total = int(self.db.scalar(count_stmt) or 0)
        return items, total

    def add_event(self, event: TicketEvent) -> TicketEvent:
        self.db.add(event)
        self.db.flush()
        return event

    def list_events(self, ticket_id: uuid.UUID) -> list[TicketEvent]:
        stmt = (
            select(TicketEvent)
            .where(TicketEvent.ticket_id == ticket_id)
            .order_by(TicketEvent.event_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def root_causes_by_codes(self, codes: list[str]) -> list[RootCause]:
        return list(self.db.scalars(select(RootCause).where(RootCause.code.in_(codes))).all())

    def add_root_cause_link(self, link: TicketRootCause) -> TicketRootCause:
        self.db.add(link)
        self.db.flush()
        return link
