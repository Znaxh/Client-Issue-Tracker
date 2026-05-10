from datetime import UTC, datetime, timedelta

import pytest

from app.models.enums import Priority
from app.services.sla_service import compute_sla_fields


@pytest.mark.parametrize(
    ("priority", "response_target", "resolution_target"),
    [
        (Priority.P1, 15, 240),
        (Priority.P2, 60, 480),
        (Priority.P3, 240, 1440),
        (Priority.P4, 480, 4320),
    ],
)
def test_due_time_per_priority(priority, response_target, resolution_target):
    opened = datetime(2026, 1, 1, tzinfo=UTC)
    result = compute_sla_fields(
        opened_at=opened,
        priority=priority,
        first_response_at=None,
        resolved_at=None,
        now=opened,
    )
    assert result["response_due_at"] == opened + timedelta(minutes=response_target)
    assert result["resolution_due_at"] == opened + timedelta(minutes=resolution_target)


def test_response_breach_true_when_late():
    opened = datetime.now(UTC)
    result = compute_sla_fields(
        opened_at=opened,
        priority=Priority.P1,
        first_response_at=opened + timedelta(minutes=16),
        resolved_at=None,
        now=opened,
    )
    assert result["response_breached"] is True


def test_resolution_breach_false_when_early():
    opened = datetime.now(UTC)
    result = compute_sla_fields(
        opened_at=opened,
        priority=Priority.P2,
        first_response_at=opened + timedelta(minutes=5),
        resolved_at=opened + timedelta(minutes=120),
        now=opened,
    )
    assert result["resolution_breached"] is False
