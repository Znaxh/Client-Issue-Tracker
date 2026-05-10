from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.models.enums import Priority


@dataclass(frozen=True)
class SLATarget:
    response_target_minutes: int
    resolution_target_minutes: int


SLA_TARGETS: dict[Priority, SLATarget] = {
    Priority.P1: SLATarget(response_target_minutes=15, resolution_target_minutes=4 * 60),
    Priority.P2: SLATarget(response_target_minutes=60, resolution_target_minutes=8 * 60),
    Priority.P3: SLATarget(response_target_minutes=4 * 60, resolution_target_minutes=24 * 60),
    Priority.P4: SLATarget(response_target_minutes=8 * 60, resolution_target_minutes=72 * 60),
}


class BusinessHoursCalendar:
    """Extension point for future business-hours SLA calculations."""

    def add_minutes(self, start: datetime, minutes: int) -> datetime:
        return start + timedelta(minutes=minutes)


def compute_sla_fields(
    *,
    opened_at: datetime,
    priority: Priority,
    first_response_at: datetime | None,
    resolved_at: datetime | None,
    now: datetime | None = None,
    calendar: BusinessHoursCalendar | None = None,
) -> dict[str, datetime | bool | int | None]:
    current = now or datetime.now(tz=opened_at.tzinfo)
    cal = calendar or BusinessHoursCalendar()
    target = SLA_TARGETS[priority]

    response_due_at = cal.add_minutes(opened_at, target.response_target_minutes)
    resolution_due_at = cal.add_minutes(opened_at, target.resolution_target_minutes)

    response_ref = first_response_at or current
    resolution_ref = resolved_at or current

    response_breached = response_ref > response_due_at
    resolution_breached = resolution_ref > resolution_due_at

    breach_minutes = 0
    if resolution_breached:
        breach_minutes = int((resolution_ref - resolution_due_at).total_seconds() // 60)

    return {
        "response_due_at": response_due_at,
        "resolution_due_at": resolution_due_at,
        "response_breached": response_breached,
        "resolution_breached": resolution_breached,
        "breach_minutes": breach_minutes,
    }
