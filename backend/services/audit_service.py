from core.db import append_audit
from models import AuditEvent


async def audit(event: AuditEvent) -> None:
    await append_audit(event)
