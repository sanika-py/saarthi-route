from typing import Optional

from pydantic import Field, model_validator

from .base import BaseDocument, Role


class User(BaseDocument):
    """Created on first sign-in (Emergent-managed Google). No password is ever stored."""

    user_id: str = Field(min_length=1)
    email: Optional[str] = None
    role: Role = Role.PENDING
    hospital_id: Optional[str] = None
    env: Optional[str] = None

    @model_validator(mode="after")
    def coordinator_needs_hospital(self):
        if self.role == Role.HOSPITAL_COORDINATOR and not self.hospital_id:
            raise ValueError("HOSPITAL_COORDINATOR requires hospital_id")
        return self
