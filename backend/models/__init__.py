from .base import BaseDocument, Capability, DataSource, EvidenceState, PyObjectId, Role, now_utc
from .user import User
from .hospital import Hospital
from .incident import Incident, IncidentLocation, Observation, ObservationKey, ObservationSource, ObservationStatus, Priority
from .evidence import Evidence, EvidenceDimension, EvidenceSource
from .acknowledgement import Acknowledgement, AckEvidenceSource, AckResponseType, AckStatus
from .verification import RequestOrigin, VerificationOutput, VerificationRequest, VerificationStatus
from .decision import AuthorisedBy, Decision, Proposal, ProposalStatus
from .restriction import Restriction
from .outcome import Outcome, OutcomeSource
from .audit import AuditEvent, ProcessedEvent

ALL_MODELS = {
    "users": User,
    "hospitals": Hospital,
    "incidents": Incident,
    "evidence": Evidence,
    "acknowledgements": Acknowledgement,
    "verification_requests": VerificationRequest,
    "decisions": Decision,
    "proposals": Proposal,
    "restrictions": Restriction,
    "outcomes": Outcome,
    "audit_events": AuditEvent,
    "processed_events": ProcessedEvent,
}
