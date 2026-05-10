from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Index, Integer, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.root_cause import RootCause
    from app.models.ticket import Ticket


class TicketRootCause(Base):
    __tablename__ = "ticket_root_causes"

    ticket_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tickets.id", ondelete="CASCADE"),
        primary_key=True,
    )
    root_cause_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("root_causes.id", ondelete="RESTRICT"),
        primary_key=True,
    )
    tagged_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    tagged_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    ticket: Mapped[Ticket] = relationship(back_populates="root_cause_links")
    root_cause: Mapped[RootCause] = relationship(back_populates="ticket_links")

    __table_args__ = (Index("ix_ticket_root_causes_root_cause_id", "root_cause_id"),)
