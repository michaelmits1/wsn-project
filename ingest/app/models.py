"""Pydantic model for a single sensor reading."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, field_validator


class Reading(BaseModel):
    node_id: int
    count: int
    temp_raw: int
    humidity_raw: int
    photo_active_raw: Optional[int] = None
    total_solar_raw: Optional[int] = None
    timestamp: Optional[datetime] = None

    @field_validator("timestamp")
    @classmethod
    def ensure_utc(cls, v: Optional[datetime]) -> Optional[datetime]:
        if v is None:
            return None
        if v.tzinfo is None:
            return v.replace(tzinfo=timezone.utc)
        return v.astimezone(timezone.utc)
