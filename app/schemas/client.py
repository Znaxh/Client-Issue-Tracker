from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import ClientTier


class ClientCreate(BaseModel):
    name: str
    industry: str | None = None
    tier: ClientTier = ClientTier.STANDARD
    timezone: str = "UTC"


class ClientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    industry: str | None
    tier: ClientTier
    timezone: str
    created_at: datetime
    updated_at: datetime
