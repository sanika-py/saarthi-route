# TEST_REPORT.md — SAARTHI
Actual results only. Never planned or predicted results. Failures are recorded as failures.

## Implemented functionality

### Step 01 — Toolchain smoke test
| Check | Method | Result |
|---|---|---|
| Backend health (internal) | `curl localhost:8001/api/health` | PASS — HTTP 200 `{"status":"OK","service":"saarthi-backend","database":"OK","demo_mode":true,"checked_at":"2026-12-15T18:49:49.470269+00:00"}` |
| Backend health (external preview URL via ingress) | `curl $REACT_APP_BACKEND_URL/api/health` | PASS — HTTP 200, same body, `database: OK` |
| Preview page `/` shows response | Playwright screenshot tool, 1920×800 | PASS — element `[data-testid=health-response]` rendered the JSON; demo banner visible |
| `.env.example` names only | Manual file review | PASS — backend: MONGO_URL, DB_NAME, JWT_SECRET, ROUTING_MODE, OSRM_URL, DEMO_MODE, CORS_ORIGINS with empty values; frontend: REACT_APP_BACKEND_URL, REACT_APP_DEMO_MODE with empty values |
| DESIGN.md Part 1 is verbatim original | Extracted text between BEGIN/END markers, `diff` + `sha256sum` against the upload | PASS — no diff; both SHA-256 `860fd1863c7192908f33c140111612a9e574fb4ab244a3bafff892672e47d6e1` |
| Safety invariants testable at Step 01 | SI-10 manual review of created files | PASS — no secrets or patient data in created files |

Automated test suites (pytest, browser E2E): not yet created at Step 01.

### Step 02 — Design system and application shell
Command: `cd frontend && CI=true yarn test --watchAll=false` → **Test Suites 3 passed, Tests 25 passed, 0 failed.**
| Suite | Tests | Result |
|---|---|---|
| EvidenceBadge.test.js | 7 states defined; each of 7 shows its text label + aria-hidden glyph; ACKNOWLEDGED detail; CACHED always shows age; no mint; unique fill/border per state; unknown input → UNKNOWN | 11/11 PASS |
| contrast.test.js | ratios below | 1/1 PASS |
| AppShell.test.js | exact banner text and no button on 8 routes; skip link first focusable; every nav link tabbable with accessible name; aria-current on active route | 13/13 PASS |

Contrast (WCAG 2.x, computed from tokens.css):
| Pair | Ratio | Required | Result |
|---|---|---|---|
| ink on white | 20.03 | 4.5 | PASS |
| ink on peach | 14.67 | 4.5 | PASS |
| ink on mint | 15.32 | 4.5 | PASS |
| ink on lavender | 13.67 | 4.5 | PASS |
| ink on sky | 15.47 | 4.5 | PASS |
| ink on brand-backdrop | 17.18 | 4.5 | PASS |
| ink on line | 16.65 | 4.5 | PASS |
| white on ink | 20.03 | 4.5 | PASS |
| muted-strong on white | 6.39 | 4.5 | PASS |
| muted-strong on brand-backdrop | 5.48 | 4.5 | PASS |
| muted-strong on line | 5.31 | 4.5 | PASS |
| muted on white (large text 18px+) | 4.48 | 3.0 | PASS |
| muted on white (normal text) | 4.48 | 4.5 | **FAIL** — therefore muted is never used below 18px; muted-strong is used instead |

Browser checks (Playwright on preview URL):
| Check | Result |
|---|---|
| Lexend computed body font; weights 400/500/600/700 loaded | PASS |
| Banner exact text on /console, /hospital, /ambulance/unassigned, /inspector/unselected, /evaluation, /outcomes, /design, /login, unknown path | PASS (9/9) |
| No horizontal scroll: 1920, 1024, 1023, 768, 375, 320 | PASS (scrollWidth == clientWidth) |
| Rail ≥1024px, bottom nav <1024px | PASS |
| Tab order: skip link → rail links; 2px solid ink outline on every focused element | PASS |
| Seven badges in greyscale | PASS with note — all distinguishable by text + glyph; EXPIRED and REPORTED have similar light fills without borders in greyscale |
| Console errors | 0 |
Testing agent: `/app/test_reports/iteration_1.json` — frontend 100%, no bugs; code-review notes applied (segment-boundary nav matching; unused Lexend 300 removed). Jest re-run after fixes: 25/25 PASS.

## Simulated functionality

### Step 04 — Backend foundation and API contracts
Command: `cd backend && python -m pytest tests -q` → **47 passed, 0 failed** (unit 23 + api 24). API tests run in the separate `<DB_NAME>_pytest` database with a fake signed-in user per role.
| Area | Tests | Result |
|---|---|---|
| Auth / roles | 401 + error format without sign-in; /api/me for all 6 roles; PENDING, coordinator, ambulance viewer get 403 on dispatcher routes; dispatcher 403 on audit/users/hospital requests | PASS |
| Coordinator isolation | H-01 coordinator sees only H-01 requests with exactly the minimum fields (observation statuses only); posting for H-02 → 403; coordinator without hospital → 403 (was 500 before fix) | PASS |
| Incidents | create INC-0009 with all UNKNOWN, completeness 0, no destination, audited; PATCH merges observations, version 1→2, completeness 17; stale version → 409 VERSION_CONFLICT | PASS |
| Validation | empty scenario / bad ambulance id / DIAGNOSED status / unknown event type → 422 VALIDATION_ERROR | PASS |
| Destination safety (SI-1) | PATCH with current_destination_id → 422 and destination unchanged; POST /api/decisions → 501 (dispatcher), 403 (coordinator); route scan: no mutating route except /api/decisions mentions current_destination_id; create/patch models lack the field | PASS |
| Events | accepted → 200; same event_id → 200 duplicate; REVOKE v3 then ACK v2 → 409 STALE {event_version 2, latest_version 3} + EVENT_REJECTED_STALE audit; EVENT_ACCEPTED_ACK / _REVOKE audits; event_id reused for another hospital → 409 EVENT_ID_REUSED | PASS |
| Roles admin | coordinator without hospital → 422; role change audited; demoting the only admin → 409; dispatcher cannot change roles (403) | PASS |
| WebSocket | hello on connect; event.accepted delivered after POST /api/events; PENDING rejected; user demoted while connected is disconnected on the next push | PASS |

Live checks against the preview URL with a real Clerk development token (dispatcher+clerk_test@example.com):
| Request | Result |
|---|---|
| GET /api/me first time | 200 `role: PENDING`, email captured |
| GET /api/incidents as PENDING | 403 FORBIDDEN |
| GET /api/incidents without token | 401 UNAUTHENTICATED |
| GET /api/incidents as DISPATCHER | 200, 8 incidents INC-0001..0008 |
| GET /api/hospitals | 200, 12 hospitals, 3 non-participating |
| GET /api/incidents/INC-0001 | 200 |
| GET /api/incidents/INC-0001/evidence | 200 `{"computed": false, "evidence": []}` |
| PATCH incident with current_destination_id | 422 extra_forbidden |
| POST /api/decisions | 501 NOT_IMPLEMENTED |
| GET /api/audit, /api/users, /api/hospital/requests as DISPATCHER | 403 |
| POST /api/events invalid body | 422 |
| wss://…/api/ws?token=… | hello received; "ping" → pong (WebSocket works through the ingress; no polling fallback needed) |
OpenAPI route list (`/api/openapi.json`) matches API_CONTRACTS.md.

Testing agent iteration_2 (`/app/test_reports/iteration_2.json`): live Clerk RBAC suite 18/19 and frontend 100%. The one failure (coordinator without hospital → 500) and 3 minor findings (event_id replay across hospitals, blocking Clerk calls, WebSocket role not re-checked) were fixed. Re-run of `backend/tests_live` after the fixes: **19/19 passed**. Jest 25/25. App database after testing: 12 hospitals, 8 incidents, 0 test events or requests left; 5 `+clerk_test` users kept for future testing.

## Simulated functionality (data)

### Step 05 — Dispatcher console and incident management
| Check | Method | Result |
|---|---|---|
| Backend suites | `pytest backend/tests` (run twice) | 51/51 PASS. New test_console.py: unknown incident created and listed with 12 broad-set candidates sorted by ETA, evidence UNKNOWN, no "readiness"; cardiac INC-0002 → exactly H-01/H-02/H-03/H-09; burns INC-0004 → only H-05 (not on portal); INC-0005 → ABSTAIN R0; timeline/summary shape and RBAC; incident IDs never reused and history scoped to the incident |
| Live suite (real Clerk tokens, preview URL) | `pytest backend/tests_live -n 0` | 25 passed, 1 skipped |
| Component tests | Jest | 27/27 PASS: IncidentCard (temporary ID, "Priority unknown", "Info 0%", "No authorised destination", select callback); CandidateCard (ETA range, declared capability, Unknown badge, "Not evaluated", "Not on portal", no readiness / % / guarantee wording, no mint, no disabled button) |
| Testing agent iteration_3 | Browser + live API | Backend 7/7. UI: counters 8/0/0, 8 incident cards, live indicator, ?incident selection, OSM map + attribution, lavender destination "None recorded", mint stored-estimate route card, candidate cards, abstain card, keyboard-only create → INC-0009 with six Unknown labels and 0 %, observation edit → Suspected + audit, requirement edit filters candidates, live WebSocket refresh of list and detail without reload |
| Findings fixed after iteration_3 | — | (1) incident ID reuse mixed audit history → monotonic counter + lifetime-scoped timeline (test added); (2) live refresh discarded open drafts → drafts kept with a stale notice, save refused by 409; (3) one failed map tile hid the map → fallback after 6 errors with no tile loaded; (4) raw capability codes and uppercase option labels → readable labels |
| Screenshots (signed in as DISPATCHER) | Playwright | `/console?incident=INC-0002` 1920 and 768; `/incidents/INC-0001` 1920 and 768; 4 candidates, live status "live", six UNKNOWN labels; scrollWidth == clientWidth at 768 on both screens |
| Clean-up | DB check | App database: 12 hospitals, 8 incidents, 0 incident events, 0 verification requests; no test databases left |

Not verified: map tile-failure fallback (coded, not triggered in testing).

### Step 07 — Evidence-Aware Reception Engine (in progress)
| Check | Method | Result |
|---|---|---|
| Engine table tests | `pytest tests/unit/test_evidence_engine.py` | 27/27 PASS: all seven display states reached; expiry at the exact boundary (and one second before); arrival window not covered → decision REPORTED; revoked then older ack stays revoked; newer ack restores; superseded ignored; conflicting sources; restriction contradicts capability; cached labelled with age and never hides revocation/expiry; unknown stays unknown; other-incident ack out of scope; purity (same output, inputs unmutated, no DB/simulator imports in uerp/); no "guaranteed/reserved/confirmed bed" wording |
| Protocol tests | `pytest tests/unit/test_exception_protocol.py` | 4/4 PASS |
| Evidence API | `pytest tests/api/test_evidence_api.py` | 3/3 PASS: expiry computed at read time with injected clock (also on console candidates); restriction after ack → CONFLICTING; revocation → REVOKED; RBAC |
| Full suites | pytest / Jest | 97/97; 31/31 |
| Screenshot | Playwright (dispatcher) | `/inspector/INC-0002?hospital=H-01` at 1920 and 375: four dimensions with badges, rule ids and explanations; no horizontal scroll |

Not yet verified: browser walk-through of expire/revoke/conflict through the portal, and testing-agent run (paused by user).


### Step 06 — Hospital reception portal and ambulance status
| Check | Method | Result |
|---|---|---|
| Backend suites | `pytest backend/tests` | 63/63 PASS. New test_reception.py (12): ack creates versioned record with server-set confirmed_at/validity/version (client confirmed_at/version → 422); limitations required for ACK_LIMITED (empty/blank → 422) and refused on plain ACK; coordinator A cannot respond/revoke/restrict for hospital B (403/404), dispatcher/viewer/admin cannot acknowledge (403); revoke → stale ack (old based_on_version) 409 STALE, revoking twice 409, new ack on the revoked version restores; replay of same event_id is a no-op (1 ack, 1 event), reuse for another incident 409; silence timeout writes NO_RESPONSE, creates no acknowledgement, late response accepted; phone verification PHONE_RECORDED + recording dispatcher, non-portal hospital request 422; restriction versioned, affected incidents get RESTRICTION event + audit notice; revocation pushed over WebSocket to dispatcher; ambulance status minimum data and REVOKED after revocation; expired ack never shown as current; responses refused for closed incident |
| Component tests | Jest | 31/31 PASS. AmbulanceView: no input/select/textarea/button/form in any state (DOM test), destination/ETA/acknowledged badge, offline shows CACHED with age and never the current state; ResponseSummary REVOKED with version |
| Live suite (real Clerk tokens) | `pytest backend/tests_live -n 0` | test_live_reception.py 7/7; full regression 32 passed, 1 skipped |
| Testing agent iteration_4 | Browser (two sessions) + live API | Coordinator at 375: only H-01 cards, exact disclaimer, arrival window, statuses only; Acknowledge, Acknowledge with limitations (blank disabled), Unable to confirm, Report exception, Revoke with confirmation; dispatcher console updated live without reload (latest response REVOKED, "Acknowledgement revoked" alert); stale tab rejected with refresh; NO_RESPONSE after 3 min with no acknowledgement and a console alert; `/ambulance/AMB-43` at 375 read-only, Online → Offline → Online; no "reserved/guarantee" wording |
| Findings fixed after iteration_4 | — | (1) offline with no destination had no CACHED badge → top-level Cached · age badge; (2) coordinator on /console saw endless loading → role guard; plus responses refused for non-active incidents (test added), candidate cards show "Request open · awaiting response", re-acknowledge de-emphasised, larger crew type |
| Screenshots | Playwright | `/hospital` 375 before/after ack-with-limitations → revoke; `/console?incident=INC-0013` 1920 after revocation; `/ambulance/AMB-31` 375 online (0 form controls) and offline (Cached · age 0 min, Offline) |
| Clean-up | DB check | TEST_ incidents INC-0013..0016 and their requests, acknowledgements, events and restrictions deleted; app database back to 12 hospitals, 8 incidents, 0 restrictions (audit entries kept, append-only) |

Not verified: realtime under multiple backend workers (single worker by design, D-21).


## Simulated functionality (data) — earlier steps

### Step 03 — Database, schemas, synthetic datasets
Command: `cd backend && python -m pytest tests/unit -q` → **23 passed, 0 failed.**
| Test file | What it checks | Result |
|---|---|---|
| test_models.py (16) | UNKNOWN observation default; all-UNKNOWN incident valid, priority UNKNOWN, completeness 0, no destination; completeness counted; bad status (DIAGNOSED, MAYBE) rejected; UNKNOWN with a value rejected; unsupported observation key rejected; every model has version + created_at; unknown fields rejected; R1 ⇔ MANDATORY_PRE_ALERT ⇔ mandatory; ack validity window, ACK_LIMITED needs limitation, REVOKED needs revoked_at_version; Decision only by DISPATCHER/MEDICAL_CONTROL; coordinator needs hospital; Mongo `_id` round trip; seed files valid (12 hospitals, 8 incidents, 3 non-participating, no destinations); required scenarios covered | PASS |
| test_data_rules.py (4) | No Aadhaar/ABHA/health-id field in any model (nested); none in seed files or backend code; `sim_ground_truth` constant; no ground-truth reference in uerp/, services/, routes/, core/, models/, seed/, routing/, server.py | PASS |
| test_seed_and_indexes.py (3) | Seed twice on a separate test database: counts unchanged, second run inserts 0; duplicate processed_events.event_id and duplicate (incident, hospital, version) acknowledgement raise DuplicateKeyError, higher version accepted; no update/delete path on audit_events anywhere in backend code | PASS |
Test database `<DB_NAME>_unit_test_seed` dropped after each test; verified none remains.

Seed on app database (`python -m seed.seed`, run twice):
| Run | hospitals | incidents | users | audit_events | non-participating |
|---|---|---|---|---|---|
| 1 | inserted 12 | inserted 8 | 0 | 20 | H-05, H-07, H-11 |
| 2 | inserted 0, already present 12 | inserted 0, already present 8 | 0 | 20 | H-05, H-07, H-11 |

Collections after seeding (count, indexes): acknowledgements 0 [ack_id, incident_hospital_version]; audit_events 20 [event_id, created_desc]; decisions 0 [decision_id, incident_created]; evidence 0 [incident_hospital_dim_version]; hospitals 12 [hospital_id]; incidents 8 [incident_id, status]; outcomes 0 [incident_id]; processed_events 0 [event_id]; proposals 0 [proposal_id, incident_status]; restrictions 0 [hospital_version]; users 0 [user_id]; verification_requests 0 [request_id, incident_id]; status_checks 0 (scaffold leftover, unused).
`GET /api/health` after the server.py refactor: HTTP 200, `database: OK`.
Secrets scan (`git grep` for live/test keys, password hashes, private keys): no matches.
Frontend: REPORTED badge border change — Jest 25/25 PASS; greyscale screenshot shows REPORTED bordered, EXPIRED unbordered.

Simulated data sources so far: synthetic hospital names/capabilities/participation and synthetic incidents (seed files). Simulator not built yet (Step 10).

## Future / deferred functionality
Not tested — not implemented: live hospital integrations, real telephony, live traffic, clinical validation, large-scale evaluation, DPDP assessment.

## Safety invariant suite (Step 11)
| Invariant | Test | Result |
|---|---|---|
| SI-1 … SI-10 | Not yet written | — |
