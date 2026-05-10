from __future__ import annotations

from sqlalchemy import Enum as SAEnum
from sqlalchemy import Integer
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.enums import Priority
from app.models.mixins import TimestampMixin


class SLAPolicy(Base, TimestampMixin):
    __tablename__ = "sla_policies"

    priority: Mapped[Priority] = mapped_column(
        SAEnum(Priority, name="ticket_priority"),
        primary_key=True,
    )
    response_target_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    resolution_target_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
