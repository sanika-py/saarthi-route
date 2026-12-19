# API_CONTRACTS.md — SAARTHI

All routes are under `/api` (ingress rule). JSON only. Auth: Clerk session token in `Authorization: Bearer <token>` (Emergent-managed Google sign-in) on everything except `/api/health` and `/api/clerk/config`. OpenAPI: `GET /api/openapi.json`, Swagger UI `/api/docs`.
Error format: `{"error": {"code", "message", "details"}}`. Codes: 401 UNAUTHENTICATED, 403 FORBIDDEN, 404 NOT_FOUND, 409 CONFLICT / VERSION_CONFLICT / STALE / EVENT_ID_REUSED, 422 VALIDATION_ERROR, 501 NOT_IMPLEMENTED, 503 UNAVAILABLE.
Roles (read from the database on every request): ADMIN, DISPATCHER, MEDICAL_CONTROL, HOSPITAL_COORDINATOR, AMBULANCE_VIEWER, PENDING (no access; default for new accounts).

## Implementation status
| Method | Path | Role | Purpose | Status |
|---|---|---|---|---|
| GET | /api/health | public | Liveness + MongoDB ping | IMPLEMENTED (Step 01) |
| GET | /api/clerk/config | public | Clerk publishable key (public) for the frontend | IMPLEMENTED (Step 04) |
| GET | /api/me | any signed-in | Own user_id, email, role, hospital_id; first call creates the user as PENDING (ADMIN if email is in ADMIN_EMAIL and verified) | IMPLEMENTED (Step 04; replaces Build Book POST /api/auth/login) |
| GET | /api/users | ADMIN | Users in this environment + role list | IMPLEMENTED (Step 04) |
| PATCH | /api/users/{user_id}/role | ADMIN | Body `{role, hospital_id}`; coordinator needs a valid hospital_id (422); last admin cannot be demoted (409); audited | IMPLEMENTED (Step 04) |
| GET | /api/incidents?status=ACTIVE | DISPATCHER, MEDICAL_CONTROL, ADMIN | List (status filter; empty = all) | IMPLEMENTED (Step 04) |
| POST | /api/incidents | DISPATCHER | Create; server assigns INC-NNNN and SYN-PT-NNNN; observations default UNKNOWN; audited; 201 | IMPLEMENTED (Step 04) |
| GET | /api/incidents/{id} | DISPATCHER, MEDICAL_CONTROL, ADMIN | Read | IMPLEMENTED (Step 04) |
| PATCH | /api/incidents/{id} | DISPATCHER, MEDICAL_CONTROL | Body must include current `version` (else 409 VERSION_CONFLICT); scenario, priority, observations (merged), capability_requirements; `current_destination_id` rejected (422); audited | IMPLEMENTED (Step 04) |
| GET | /api/hospitals | DISPATCHER, MEDICAL_CONTROL, ADMIN | Registry with participation flag and data_source | IMPLEMENTED (Step 04) |
| GET | /api/incidents/{id}/evidence | DISPATCHER, MEDICAL_CONTROL, ADMIN | Evidence Engine output per permitted hospital, computed at read time with the server clock (`core/clock.py`, injectable in tests): display_state, decision_state, label, rule_id, explanation, basis, dimensions{capability, reception, temporal, integrity}{state, rule_id, explanation, source, conflicts}, arrival_window(+_covered), conflicts, source, version, verified_at, incident_scope, valid_until, expired, revoked, limitations, age_min; plus stored_evidence | IMPLEMENTED (Step 07) |
| GET | /api/incidents/{id}/candidates | DISPATCHER, MEDICAL_CONTROL, ADMIN | Clinical policy filter (declared capabilities ⊇ requirements; none = broad set of general-emergency hospitals), sorted by stored ETA estimate; each row: declared capabilities, participating, data_source, route {distance_km, eta_min_low/high, method STORED_STRAIGHT_LINE_ESTIMATE, label}, evidence {state UNKNOWN, age_min null, computed false}; empty set → `abstain: {output ABSTAIN, rule_id R0, reason}` | IMPLEMENTED (Step 05) |
| GET | /api/incidents/{id}/timeline | DISPATCHER, MEDICAL_CONTROL, ADMIN | events, verification_requests, decisions, changes (audit), scoped to this incident's lifetime | IMPLEMENTED (Step 05) |
| GET | /api/console/summary | DISPATCHER, MEDICAL_CONTROL, ADMIN | active_incidents, open_verification_requests, alerts (latest REVOKE / RESTRICTION / NO_RESPONSE / UNABLE_TO_CONFIRM events) | IMPLEMENTED (Step 05) |
| GET | /api/incidents/{id}/verification | DISPATCHER, MEDICAL_CONTROL, ADMIN | Ranked Selective Verification Engine outputs (R0–R6) with reasons, inputs, R1 mandatory pre-alert, communication_workload, response_versions; optional query params `remaining_window_min`, `expected_latency_min` | IMPLEMENTED (Step 08) |
| POST | /api/incidents/{id}/verification | DISPATCHER | Asynchronous creation of R1 mandatory pre-alert + actionable verification_requests (`ESCALATE`/`VERIFY_FIRST`/`OPTIONAL_FOLLOW_UP`), audited and pushed via WebSocket; returns immediately without awaiting replies (SI-2, SI-8) | IMPLEMENTED (Step 08) |
| POST | /api/events | DISPATCHER, HOSPITAL_COORDINATOR (own hospital, source PORTAL), ADMIN | Idempotent versioned event ingest (details below) | IMPLEMENTED (Step 04) |
| GET | /api/hospital/requests | HOSPITAL_COORDINATOR | Own hospital only, one card per incident: request_id, incident_id, hospital_id, mandatory, status, origin, arrival_window{eta_min_low, eta_min_high, earliest_at, latest_at, label}, response_due_at, capability_requirements, observation_statuses (statuses only, no values), response_version, latest_response{ack_id, response_type, status, version, revoked_at_version, limitations, evidence_source, confirmed_at, valid_from, valid_until, state, note}; plus hospital_name and active restrictions; coordinator without hospital → 403 | IMPLEMENTED (Step 04, extended Step 06) |
| POST | /api/incidents/{id}/reception-requests | DISPATCHER | Body {hospital_id}. Manual reception request (origin DISPATCHER, status SENT, response_due_at = now + 3 min). 422 NOT_PARTICIPATING for non-portal hospitals, 409 REQUEST_OPEN if one is open, 409 for non-active incident | IMPLEMENTED (Step 06) |
| POST | /api/acknowledgements | HOSPITAL_COORDINATOR | Body {event_id, incident_id, hospital_id (must be own), response_type ACK/ACK_LIMITED/UNABLE_TO_CONFIRM, limitations[] (required for ACK_LIMITED, refused for ACK), valid_minutes (default 30, max 120), based_on_version}. Needs an existing request for the pair. Server sets confirmed_at, valid_from/until, version, responder_ref. 409 STALE, duplicate event_id → {duplicate:true} | IMPLEMENTED (Step 06) |
| POST | /api/acknowledgements/{ack_id}/revoke | HOSPITAL_COORDINATOR | Body {event_id, based_on_version, reason?}. Own hospital only (else 404); only the ACTIVE response (else 409 NOT_ACTIVE); sets REVOKED + revoked_at_version; audit RECEPTION_REVOKED on the incident + push ack.revoked | IMPLEMENTED (Step 06) |
| POST | /api/phone-verifications | DISPATCHER | Same body as acknowledgements plus responder_ref (required: hospital desk/role). evidence_source PHONE_RECORDED, recorded_by = dispatcher id | IMPLEMENTED (Step 06) |
| POST | /api/restrictions | HOSPITAL_COORDINATOR | Body {event_id, hospital_id (own), scope, capabilities_affected[]}. Versioned per hospital; each active linked incident gets a RESTRICTION event + RESTRICTION_NOTICE audit; push restriction.reported | IMPLEMENTED (Step 06) |
| GET | /api/ambulance/{ambulance_id}/status | AMBULANCE_VIEWER, DISPATCHER, MEDICAL_CONTROL, ADMIN | Read-only: active incident (id, priority, locality, capability needs), destination, stored route/ETA, reception state of destination, active restrictions, last 10 updates. No observations or patient reference | IMPLEMENTED (Step 06) |
| (job) | NO_RESPONSE sweep | server | Every 10 s: open requests past response_due_at → NO_RESPONSE + incident event + audit + push. Never creates an acknowledgement | IMPLEMENTED (Step 06) |
| GET | /api/incidents/{id}/proposals | DISPATCHER, MEDICAL_CONTROL, ADMIN | Decision Stability Engine state (`PRESERVE`/`REASSESSMENT_PROPOSED`/`ESCALATED`/`ABSTAINED`), persisted pending/past proposals with consequences, active disruptions | IMPLEMENTED (Step 09) |
| POST | /api/decisions | DISPATCHER, MEDICAL_CONTROL | The ONLY route that sets `current_destination_id` (SI-1); body `{incident_id, to_hospital_id, rationale?, proposal_id?}`; writes Decision + audit + new R1 mandatory pre-alert + WebSocket push | IMPLEMENTED (Step 09) |
| POST | /api/incidents/{id}/proposals/{proposal_id}/decline | DISPATCHER, MEDICAL_CONTROL | Declines a pending proposal and preserves current destination; audited | IMPLEMENTED (Step 09) |
| POST | /api/incidents/{id}/escalate | DISPATCHER, MEDICAL_CONTROL | Escalates incident to medical control without changing destination; audited + pushed | IMPLEMENTED (Step 09) |
| POST | /api/incidents/{id}/disruptions | DISPATCHER, MEDICAL_CONTROL, ADMIN | Records simulated traffic/flood disruption (`delay_multiplier`, `delay_minutes`, `reason`), evaluates stability (may create proposal, never changes destination) | IMPLEMENTED (Step 09) |
| GET | /api/routing/{incident_id} | DISPATCHER, MEDICAL_CONTROL, AMBULANCE_VIEWER, ADMIN | Route polyline, ETA, `source`/`source_label` (`STORED`/`OSRM`/`STORED_FALLBACK`), `disruption_label`, and `stops` fallback | IMPLEMENTED (Step 09) |
| GET | /api/outcomes | DISPATCHER, MEDICAL_CONTROL, ADMIN | List recorded handover outcomes with pure `uerp/reconciliation.py` comparison against evidence snapshot | IMPLEMENTED (Step 10) |
| POST | /api/outcomes | DISPATCHER | Record handover outcome (`arrival_at`, `handover_at`, `reception_as_expected`, `capability_mismatch`, `destination_changed`, `further_transfer`, `mismatch_reason`, `outcome_source`), 409 duplicate, audited | IMPLEMENTED (Step 10) |
| GET | /api/simulation/injectors | DISPATCHER, MEDICAL_CONTROL, ADMIN | List all 14 adversarial failure injectors and Limitations statements | IMPLEMENTED (Step 10) |
| POST | /api/simulation/run | ADMIN, DISPATCHER | Run deterministic seeded evaluation (`seed`, optional `failure_injectors`) comparing B1–B5 vs PROPOSED UERP 2.0, store run in `simulation_runs`, audited | IMPLEMENTED (Step 10) |
| GET | /api/simulation/results | DISPATCHER, MEDICAL_CONTROL, ADMIN | Stored simulation runs and Limitations | IMPLEMENTED (Step 10) |
| GET | /api/audit?limit=&entity= | ADMIN, MEDICAL_CONTROL | Audit trail, newest first (entity = prefix filter) | IMPLEMENTED (Step 04) |
| WS | /api/ws?token=<clerk session token> | any non-PENDING | Messages `{type, data}`: hello, pong (reply to "ping"), incident.created, incident.updated, event.accepted. Coordinators only get their hospital's events. Role re-read on every push; demoted users are disconnected (close 4403); bad token close 4401 | IMPLEMENTED (Step 04); WebSocket works through the preview ingress, so no polling fallback was needed |

Note: the WebSocket path is placed under `/api` so the ingress routes it to the backend; the Build Book's `/ws` maps to `/api/ws`.

## Implemented contract details

### GET /api/health
Response 200:
```json
{"status": "OK", "service": "saarthi-backend", "database": "OK", "demo_mode": true, "checked_at": "<ISO-8601 UTC>"}
```
`status` is `DEGRADED` and `database` is `UNREACHABLE` if the MongoDB ping fails (still HTTP 200, so the page can display it).

## Event envelope (POST /api/events, implemented Step 04)
```json
{"event_id": "uuid", "incident_id": "INC-0007", "hospital_id": "H-01", "version": 3,
 "type": "ACK | ACK_LIMITED | UNABLE_TO_CONFIRM | REVOKE | RESTRICTION | REPORT | NO_RESPONSE | PHONE_RECORDED",
 "source": "PORTAL | PHONE_RECORDED | SYNTHETIC_FEED", "payload": {}, "reported_at": "ISO-8601"}
```
Rules (implemented and tested): order of checks is role/scope → duplicate → version gate.
- Scope: coordinators may only send for their own hospital with source PORTAL (403); unknown incident/hospital → 422; invalid body → 422.
- Duplicate `event_id` for the same incident+hospital → 200 `{"duplicate": true, "original_outcome": "ACCEPTED"|"STALE"}`, nothing written. The same `event_id` reused for a different incident or hospital → 409 `EVENT_ID_REUSED`.
- `version` ≤ latest accepted version for that incident+hospital → 409 `STALE`, `details: {event_version, latest_version}`, audit `EVENT_REJECTED_STALE`. A newer version after a REVOKE is accepted as an event; whether it restores an acknowledgement is decided by the Evidence Engine in Step 07.
- Accepted → 200 `{"accepted": true, "event_id", "version"}`, stored in `incident_events`, audit `EVENT_ACCEPTED_<type>`, pushed on the WebSocket as `event.accepted`. Events never change a destination.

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
| processed_events | event_id (unique), incident_id, hospital_id, outcome (ACCEPTED/STALE) |
| incident_events | accepted event log: event_id, incident_id, hospital_id, version (unique per incident+hospital), type, source, payload, reported_at, actor, received_at (added Step 04, see brain.md D-19) |
| sim_ground_truth | simulator-only; never read by uerp/ or services/ |
Every document also has `_id`, `created_at`, `version`.
