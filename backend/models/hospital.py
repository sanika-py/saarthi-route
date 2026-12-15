from pydantic import Field

from .base import BaseDocument, Capability, DataSource


class Hospital(BaseDocument):
    """Synthetic facility. Name, capabilities and participation are synthetic; data_source labels the location."""

    hospital_id: str = Field(pattern=r"^H-\d{2}$")
    name: str = Field(min_length=1)
    locality: str
    lat: float = Field(ge=18.85, le=19.35)
    lng: float = Field(ge=72.75, le=73.10)
    declared_capabilities: list[Capability] = Field(min_length=1)
    participating: bool
    data_source: DataSource
    location_reference: str
    synthetic_record: bool = True
