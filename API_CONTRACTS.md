# API_CONTRACTS.md — SAARTHI

All routes are under `/api` (ingress rule). JSON only. Auth required on everything except `/api/health` and login.
Error format: `{"error": {"code", "message", "details"}}`. Validation 422, version conflict 409, forbidden 403, not found / not yours 404.
Roles: DISPATCHER, HOSPITAL_COORDINATOR, MEDICAL_CONTROL, AMBULANCE_VIEWER, ADMIN.

## Implementation status
| Method | Path | Role | Purpose | Status |
|---|---|---|---|---|
| GET | /api/health | public | Liveness + MongoDB ping | IMPLEMENTED (Step 01) |
| POST | /api/auth/login | any | Login (method pending D-06) | PLANNED Step 04 |
| GET / POST | /api/incidents | dispatcher | List, create | PLANNED Step 04/05 |
| GET / PATCH | /api/incidents/{id} | dispatcher | Read, update observations and requirements | PLANNED Step 04/05 |
| GET | /api/hospitals | dispatcher | Registry with participation flag | PLANNED Step 04 |
| GET | /api/incidents/{id}/evidence | dispatcher, medical control | Evidence per candidate, computed fresh | PLANNED Step 07 |
| GET | /api/incidents/{id}/verification | dispatcher | Ranked verification outputs with reasons | PLANNED Step 08 |
| POST | /api/events | system, hospital | Idempotent versioned event ingest | PLANNED Step 04 |
| GET | /api/hospital/requests | hospital coordinator | Own hospital only, minimum necessary data | PLANNED Step 06 |
| POST | /api/acknowledgements | hospital coordinator | ACK, ACK with limitations, UNABLE_TO_CONFIRM | PLANNED Step 06 |
| POST | /api/acknowledgements/{id}/revoke | hospital coordinator | Revocation | PLANNED Step 06 |
| POST | /api/phone-verifications | dispatcher | Record a telephone verification | PLANNED Step 07 |
| GET | /api/incidents/{id}/proposals | dispatcher | Pending reassessment proposals | PLANNED Step 09 |
| POST | /api/decisions | dispatcher, medical control | Human-authorised destination decision | PLANNED Step 09 |
| GET | /api/routing/{incident_id} | dispatcher, ambulance viewer | Route and ETA for current destination | PLANNED Step 09 |
| POST | /api/outcomes | dispatcher | Record outcome | PLANNED Step 10 |
| POST | /api/simulation/run | admin, dispatcher | Run scenario set with seed | PLANNED Step 10 |
| GET | /api/simulation/results | dispatcher | Stored metrics | PLANNED Step 10 |
| GET | /api/audit | admin, medical control | Audit trail | PLANNED Step 04+ |
| WS | /api/ws | authenticated | Push evidence, proposal and decision events (fallback: polling) | PLANNED Step 04 |

Note: the WebSocket path is placed under `/api` so the ingress routes it to the backend; the Build Book's `/ws` maps to `/api/ws`.

## Implemented contract details

### GET /api/health
Response 200:
```json
{"status": "OK", "service": "saarthi-backend", "database": "OK", "demo_mode": true, "checked_at": "<ISO-8601 UTC>"}
```
`status` is `DEGRADED` and `database` is `UNREACHABLE` if the MongoDB ping fails (still HTTP 200, so the page can display it).

## Event envelope (planned, Step 04)
```json
{"event_id": "uuid", "incident_id": "INC-0007", "hospital_id": "H-01", "version": 3,
 "type": "ACK | ACK_LIMITED | UNABLE_TO_CONFIRM | REVOKE | RESTRICTION | REPORT | NO_RESPONSE | PHONE_RECORDED",
 "source": "PORTAL | PHONE_RECORDED | SYNTHETIC_FEED", "payload": {}, "reported_at": "ISO-8601"}
```
Rules: duplicate `event_id` → no-op (200, `duplicate: true`); lower `version` → 409 STALE and audit-logged; after REVOKE at version v only an ACK with version > v restores it.

## Collections (Build Book 9.1)
| Collection | Key fields |
|---|---|
| users | user_id (sign-in provider id), email, role (ADMIN/DISPATCHER/MEDICAL_CONTROL/HOSPITAL_COORDINATOR/AMBULANCE_VIEWER/PENDING), hospital_id (coordinators), env — no password (Emergent-managed Google sign-in) |
| hospitals | hospital_id, name, locality, lat, lng, declared_capabilities[], participating, data_source (PUBLIC/SYNTHETIC location), location_reference, synthetic_record |
| incidents | incident_id, priority, completeness_pct, observations{value,status UNKNOWN/SUSPECTED/ASSESSED,source}, capability_requirements[], current_destination_id, ambulance_id, status |
| evidence | incident_id, hospital_id, dimension (capability/reception/temporal/integrity), state, source, reported_at, version |
| acknowledgements | ack_id, incident_id, hospital_id, evidence_source, responder_ref, confirmed_at, valid_from, valid_until, limitations[], version, status (ACTIVE/REVOKED/SUPERSEDED), revoked_at_version |
| verification_requests | request_id, incident_id, hospital_id, output, reason, mandatory, status, created_at |
| decisions | decision_id, incident_id, from_hospital_id, to_hospital_id, authorised_by, rationale, consequences_shown{}, created_at |
| proposals | proposal_id, incident_id, trigger, candidate_hospital_id, consequences{}, status (PENDING/ACCEPTED/DECLINED/EXPIRED) |
| restrictions | hospital_id, scope, reported_at, version, active |
| outcomes | incident_id, arrival_at, handover_at, reception_as_expected, capability_mismatch, destination_changed, further_transfer, mismatch_reason, outcome_source |
| audit_events | event_id, actor, action, entity, before, after, created_at (append-only) |
| processed_events | event_id (unique) |
| sim_ground_truth | simulator-only; never read by uerp/ or services/ |
Every document also has `_id`, `created_at`, `version`.
