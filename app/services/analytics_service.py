from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.repositories.analytics_repo import AnalyticsRepository


class AnalyticsService:
    def __init__(self, db: Session):
        self.repo = AnalyticsRepository(db)

    def _default_range(
        self, date_from: datetime | None, date_to: datetime | None
    ) -> tuple[datetime, datetime]:
        end = date_to or datetime.now(UTC)
        start = date_from or (end - timedelta(days=84))
        return start, end

    def kpis(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> dict:
        start, end = self._default_range(date_from, date_to)
        row = self.repo.run(
            "kpis", date_from=start, date_to=end, client_id=client_id, priority=priority
        )[0]
        return row

    def weekly_volume(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "weekly_volume", date_from=start, date_to=end, client_id=client_id, priority=priority
        )

    def sla_compliance(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "sla_compliance", date_from=start, date_to=end, client_id=client_id, priority=priority
        )

    def mtta_mttr(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> dict:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "mtta_mttr", date_from=start, date_to=end, client_id=client_id, priority=priority
        )[0]

    def breach_breakdown(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "breach_breakdown", date_from=start, date_to=end, client_id=client_id, priority=priority
        )

    def root_causes(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "root_causes", date_from=start, date_to=end, client_id=client_id, priority=priority
        )

    def aging(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "aging", date_from=start, date_to=end, client_id=client_id, priority=priority
        )

    def high_risk_open_tickets(
        self,
        date_from: datetime | None,
        date_to: datetime | None,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        start, end = self._default_range(date_from, date_to)
        return self.repo.run(
            "high_risk_open_tickets",
            date_from=start,
            date_to=end,
            client_id=client_id,
            priority=priority,
        )
