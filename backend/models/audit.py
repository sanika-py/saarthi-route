import uuid
from typing import Any, Optional

from pydantic import Field

from .base import BaseDocument


class AuditEvent(BaseDocument):
    """Append-only. Written only through core.db.append_audit."""

    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    actor: str = Field(min_length=1)
    action: str = Field(min_length=1)
    entity: str = Field(min_length=1)
    before: Optional[dict[str, Any]] = None
    after: Optional[dict[str, Any]] = None


class ProcessedEvent(BaseDocument):
    event_id: str = Field(min_length=1)
    incident_id: Optional[str] = None
    hospital_id: Optional[str] = None
    outcome: str = "ACCEPTED"
    ref: Optional[str] = None
