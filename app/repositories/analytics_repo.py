from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import text
from sqlalchemy.orm import Session


class AnalyticsRepository:
    def __init__(self, db: Session):
        self.db = db
        self._queries = self._load_queries()

    @staticmethod
    def _load_queries() -> dict[str, str]:
        from pathlib import Path

        sql_path = Path(__file__).resolve().parent.parent / "sql" / "reports.sql"
        content = sql_path.read_text(encoding="utf-8")
        chunks = [c.strip() for c in content.split("-- ") if c.strip()]
        queries: dict[str, str] = {}
        for chunk in chunks:
            name, body = chunk.split("\n", 1)
            queries[name.strip()] = body.strip()
        return queries

    def run(
        self,
        query_name: str,
        *,
        date_from: datetime,
        date_to: datetime,
        client_id: uuid.UUID | None,
        priority: str | None,
    ) -> list[dict]:
        params = {
            "date_from": date_from,
            "date_to": date_to,
            "client_id": client_id,
            "priority": priority,
        }
        rows = self.db.execute(text(self._queries[query_name]), params).mappings().all()
        return [dict(r) for r in rows]
