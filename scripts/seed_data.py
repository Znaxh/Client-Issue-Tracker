from __future__ import annotations

import argparse
import random
from datetime import UTC, datetime, timedelta

from faker import Faker
from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.models.client import Client
from app.models.enums import (
    Category,
    ClientTier,
    Priority,
    RootCauseCode,
    TicketEventType,
    TicketStatus,
    UserRole,
)
from app.models.root_cause import RootCause
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_root_cause import TicketRootCause
from app.models.user import User
from app.services.sla_service import compute_sla_fields

faker = Faker()


def weighted_choice(weights: dict[str, float]) -> str:
    keys = list(weights.keys())
    vals = list(weights.values())
    return random.choices(keys, weights=vals, k=1)[0]


def seed(reset: bool = False, ticket_count: int = 1200) -> None:
    random.seed(42)
    Faker.seed(42)
    session = SessionLocal()
    now = datetime.now(UTC)
    try:
        if reset:
            for model in (TicketRootCause, TicketEvent, Ticket, User, Client):
                session.execute(delete(model))
            session.commit()

        clients = [
            Client(
                name=f"{faker.company()} {suffix}",
                industry=random.choice(["Fintech", "Healthcare", "Retail", "Logistics", "SaaS"]),
                tier=random.choice(
                    [ClientTier.STANDARD, ClientTier.PREMIUM, ClientTier.ENTERPRISE]
                ),
                timezone=random.choice(
                    ["UTC", "Asia/Kolkata", "America/New_York", "Europe/London"]
                ),
            )
            for suffix in [
                "Corp",
                "Group",
                "Ltd",
                "Holdings",
                "Systems",
                "Digital",
                "Tech",
                "Labs",
                "Works",
                "Partners",
            ]
        ]
        session.add_all(clients)

        teams = ["Tier1", "Tier2", "Platform"]
        users: list[User] = []
        for idx in range(20):
            users.append(
                User(
                    name=faker.name(),
                    email=f"agent{idx + 1}@example.com",
                    role=random.choices(
                        [UserRole.ENGINEER, UserRole.MANAGER, UserRole.ANALYST], [0.75, 0.15, 0.10]
                    )[0],
                    team_name=random.choice(teams),
                    active=True,
                )
            )
        session.add_all(users)
        session.flush()

        root_causes = list(session.scalars(select(RootCause)).all())
        priorities = {x.name: x for x in Priority}
        statuses = [
            TicketStatus.OPEN,
            TicketStatus.IN_PROGRESS,
            TicketStatus.RESOLVED,
            TicketStatus.CLOSED,
            TicketStatus.REOPENED,
        ]
        for i in range(ticket_count):
            opened_at = now - timedelta(
                days=random.uniform(0.0, 120.0), hours=random.uniform(0.0, 23.0)
            )
            priority = priorities[weighted_choice({"P1": 0.1, "P2": 0.2, "P3": 0.4, "P4": 0.3})]
            category = random.choice(list(Category))
            client = random.choice(clients)
            assignee = random.choice(users)
            status = random.choices(statuses, [0.2, 0.2, 0.25, 0.25, 0.1])[0]

            response_delay_min = max(1, int(random.gauss(90, 120)))
            resolution_delay_min = max(60, int(random.gauss(900, 1200)))
            first_response_at = opened_at + timedelta(minutes=response_delay_min)
            resolved_at = None
            closed_at = None

            if status in {TicketStatus.RESOLVED, TicketStatus.CLOSED}:
                resolved_at = opened_at + timedelta(minutes=resolution_delay_min)
                if status == TicketStatus.CLOSED:
                    closed_at = resolved_at + timedelta(minutes=random.randint(10, 600))

            sla = compute_sla_fields(
                opened_at=opened_at,
                priority=priority,
                first_response_at=first_response_at,
                resolved_at=resolved_at,
                now=now,
            )
            ticket = Ticket(
                ticket_number=f"TIC-{opened_at.year}-{i + 1:06d}",
                client_id=client.id,
                assignee_id=assignee.id,
                title=faker.sentence(nb_words=6),
                description=faker.paragraph(nb_sentences=3),
                category=category,
                priority=priority,
                status=status,
                opened_at=opened_at,
                first_response_at=first_response_at,
                resolved_at=resolved_at,
                closed_at=closed_at,
                response_due_at=sla["response_due_at"],
                resolution_due_at=sla["resolution_due_at"],
                response_breached=bool(sla["response_breached"]),
                resolution_breached=bool(sla["resolution_breached"]),
            )
            session.add(ticket)
            session.flush()

            event_rows = [
                TicketEvent(
                    ticket_id=ticket.id,
                    event_type=TicketEventType.CREATED,
                    new_value=TicketStatus.OPEN.value,
                    actor_user_id=assignee.id,
                    event_at=opened_at,
                ),
                TicketEvent(
                    ticket_id=ticket.id,
                    event_type=TicketEventType.COMMENTED,
                    new_value="responded",
                    actor_user_id=assignee.id,
                    event_at=first_response_at,
                ),
            ]
            if status in {TicketStatus.RESOLVED, TicketStatus.CLOSED}:
                event_rows.append(
                    TicketEvent(
                        ticket_id=ticket.id,
                        event_type=TicketEventType.STATUS_CHANGED,
                        old_value=TicketStatus.IN_PROGRESS.value,
                        new_value=TicketStatus.RESOLVED.value,
                        actor_user_id=assignee.id,
                        event_at=resolved_at,
                    )
                )
            if status == TicketStatus.CLOSED and closed_at:
                event_rows.append(
                    TicketEvent(
                        ticket_id=ticket.id,
                        event_type=TicketEventType.CLOSED,
                        old_value=TicketStatus.RESOLVED.value,
                        new_value=TicketStatus.CLOSED.value,
                        actor_user_id=assignee.id,
                        event_at=closed_at,
                    )
                )
            session.add_all(event_rows)

            if random.random() < 0.8:
                rc_count = random.choices([1, 2, 3], [0.65, 0.25, 0.10])[0]
                preferred = [
                    RootCauseCode.CONFIG.value,
                    RootCauseCode.DATA_QUALITY.value,
                    RootCauseCode.INTEGRATION.value,
                ]
                selected_codes = set(random.sample(preferred, k=1))
                while len(selected_codes) < rc_count:
                    selected_codes.add(random.choice([r.code for r in root_causes]))
                for rc in root_causes:
                    if rc.code in selected_codes:
                        session.add(
                            TicketRootCause(
                                ticket_id=ticket.id,
                                root_cause_id=rc.id,
                                tagged_by=assignee.id,
                            )
                        )

            if status in {TicketStatus.RESOLVED, TicketStatus.CLOSED} and random.random() < 0.05:
                session.add(
                    TicketEvent(
                        ticket_id=ticket.id,
                        event_type=TicketEventType.REOPENED,
                        new_value=TicketStatus.REOPENED.value,
                        actor_user_id=assignee.id,
                        event_at=(resolved_at or now) + timedelta(hours=4),
                    )
                )

        session.commit()
        print(f"Seed complete: {len(clients)} clients, {len(users)} users, {ticket_count} tickets")
    finally:
        session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true")
    parser.add_argument("--tickets", type=int, default=1200)
    args = parser.parse_args()
    seed(reset=args.reset, ticket_count=args.tickets)
