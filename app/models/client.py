from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum as SAEnum
from sqlalchemy import String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ClientTier
from app.models.mixins import TimestampMixin

if TYPE_CHECKING:
    from app.models.ticket import Ticket


class Client(Base, TimestampMixin):
    __tablename__ = "clients"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False, unique=True)
    industry: Mapped[str | None] = mapped_column(String(80), nullable=True)
    tier: Mapped[ClientTier] = mapped_column(
        SAEnum(ClientTier, name="client_tier"),
        nullable=False,
        default=ClientTier.STANDARD,
    )
    timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")

    tickets: Mapped[list[Ticket]] = relationship(
        back_populates="client",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Client {self.name} ({self.tier.value})>"
