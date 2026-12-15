# brain.md — SAARTHI permanent source of truth

## 1. Project overview
SAARTHI — Emergency Intelligence & Coordination System. Tagline: Every second. A better decision.
Hackathon: Singularity 2.0. Problem: PS-01 Golden-Hour Ambulance Routing & Hospital Pre-Alert, Mumbai.
Status label: synthetic-data research demonstration. Not clinically validated. Not for live emergency use.

SAARTHI is a dispatcher-led, uncertainty-aware coordination layer over existing emergency services. It answers one question: how reliable is the evidence behind this ambulance destination, and what is the least communication needed to make it more reliable? It is not an ambulance tracker and does not replace clinical judgement, ambulance dispatch or hospital management systems.

What SAARTHI never does: diagnose, reroute automatically, wait for a hospital reply before departure, trust hospital data by default, promise admission or physical resources, require Aadhaar/ABHA/full records, or treat silence as acceptance or refusal.

## 2. Latest approved requirements
Source of truth: "SAARTHI — Build Book for Emergent" (PDF supplied by the user) plus the approved plan-mode plan. UERP 2.0 revisions take precedence over earlier assumptions.
- Execution is prompt-gated: Steps 01–12 in order, each stops for user approval. No step may be skipped or reordered.
- Current prompt: Step 01 only (setup, docs, smoke test). No application features.
- Approved Phase 1 MVP scope (built across Steps 02–09): role-based sign-in, permanent demo banner, dispatcher console, incident creation/detail, hospital registry (10–12 synthetic Mumbai hospitals, 2–3 non-participating), clinical policy filter, OSRM routes with stored fallback, evidence engine + inspector, selective verification queue R0–R6, telephone verification entry, mobile-first hospital portal, human-authorised destination, deterministic failure scenarios, audit log, editable demo parameters.
- Phase 2: Decision Stability Engine full flow, medical control approval, ambulance read-only view + offline cache, outcome reconciliation.
- Phase 3: independent simulator, baselines B1–B5 vs UERP 2.0, evaluation dashboard, export.
- No LLM, no diagnostic AI, no paid APIs. Deterministic Python rules only.

## 3. UERP 2.0 specification
Five engines (pure, deterministic, side-effect free, in `backend/uerp/`):
1. Evidence-Aware Reception Engine — provenance, freshness, incident relevance, validity windows, contradictions.
2. Selective Verification Engine — verifies only what could change an authorised decision.
3. Decision Stability Engine — separates evidence updates from destination decisions; preserves the current destination unless a material change occurs and a human authorises reassessment.
4. Reception Exception Protocol — incident-specific acknowledgements, limitations, unable-to-confirm, silence, phone verification, restrictions, revocation.
5. Outcome Reconciliation Engine — compares reception evidence with what actually happened at handover.

### 3.1 Evidence states
UNKNOWN, REPORTED, ACKNOWLEDGED, EXPIRED, CONFLICTING, REVOKED, CACHED, CLOSED.
Display precedence: REVOKED > CONFLICTING > EXPIRED > ACKNOWLEDGED > REPORTED > CACHED > UNKNOWN.
- ACKNOWLEDGED holds only if incident ID matches, ack is latest non-superseded version, not revoked, and now is inside the validity window. If the window does not cover the arrival window: "Acknowledged — arrival window not covered", treated as REPORTED for decisions.
- EXPIRED computed server-side at read time, never trusted from the client.
- CONFLICTING when two sources disagree on the same dimension, or a restriction contradicts a reported capability.
- CACHED = offline last-known data, always labelled with its age. Connectivity tracked separately from acknowledgement state.
- Events carry `event_id` and a per-(incident, hospital) `version`. Duplicate event_id = no-op. Lower version = logged STALE and rejected. After revocation at version v, only a new acknowledgement with version > v restores it.
- Silence stored as NO_RESPONSE with timestamp.
- Wording: "Reception acknowledged by hospital", never "bed reserved" or "admission guaranteed".

### 3.2 Selective verification rules (first match wins)
| Rule | Condition | Output |
|---|---|---|
| R0 | No clinically permissible candidate | ABSTAIN and escalate to medical control |
| R1 | Current destination: mandatory pre-alert | Always sent, MANDATORY, outside ranking (SI-8) |
| R2 | Current destination evidence REVOKED, CONFLICTING or EXPIRED | ESCALATE |
| R3 | Current destination UNKNOWN or REPORTED, response latency fits remaining window | VERIFY_FIRST (never blocks departure) |
| R4 | Alternate within ETA threshold, capability advantage, evidence not ACKNOWLEDGED | OPTIONAL_FOLLOW_UP |
| R5 | Alternate dominated on ETA with no capability advantage, or already validly acknowledged | NO_ROUTINE_VERIFICATION |
| R6 | Remaining window shorter than expected response latency | ABSTAIN from verification, preserve destination, log reason |
Every output carries `reason`, inputs used, and `rule_id`.

### 3.3 Decision stability
States: PRESERVE, ELIGIBLE_FOR_REASSESSMENT, REASSESSMENT_PROPOSED, ESCALATED, ABSTAINED.
Material change: current destination evidence becomes REVOKED/EXPIRED/CONFLICTING; route ETA worsens beyond ETA_CHANGE_MATERIAL_MIN; authorised user changes capability requirements; an alternate gains a valid acknowledgement with capability advantage.
Evidence updates never write a destination. Only POST /api/decisions by DISPATCHER or MEDICAL_CONTROL does. Consequences shown: ETA delta, evidence delta, pre-alert re-send needed, previous hospital notice needed.

### 3.4 Synthetic parameters (`backend/uerp/params.py`, labelled "synthetic, requires clinical approval")
ETA_DELTA_MATERIAL_MIN, ACK_DEFAULT_VALIDITY_MIN, RESPONSE_LATENCY_EST_MIN, REASSESS_WINDOW_MIN, ETA_CHANGE_MATERIAL_MIN. Values not yet set (Step 07).

## 4. Safety constraints and invariants (binding)
- SI-1 No code path changes an incident's destination without an authorised human decision record.
- SI-2 Departure/dispatch never waits on a hospital acknowledgement or verification.
- SI-3 An expired, revoked or conflicting acknowledgement is never displayed as current.
- SI-4 An older event never overwrites a newer revocation or newer version.
- SI-5 Hospital silence is stored as NO_RESPONSE, never as acceptance or refusal.
- SI-6 Unknown patient condition is a valid input and stays UNKNOWN.
- SI-7 The decision engine cannot read simulator ground truth (enforced by a test).
- SI-8 Selective verification never suppresses the mandatory pre-alert to the current destination.
- SI-9 No UI text claims guaranteed admission, treatment or physical resource reservation.
- SI-10 No real patient data, credentials or secrets appear in code, docs or logs.
Mandatory clinical communications and critical safety escalations bypass routine selective-verification filters.
A step is VERIFIED only when its own acceptance criteria and every invariant testable at that point pass.

## 5. Architecture
Modular monolith (diagrams in ARCHITECTURE.md): React SPA → REST `/api` + WebSocket (or 3-second polling fallback) → FastAPI app with routers/services → `uerp/` pure engines → MongoDB. `simulation/` is a separate package; ground truth in its own collection; engines have no import path or DB access to it.

## 6. Directory structure
Current (actual, after Step 03):
```
/app
├── brain.md  TASKS.md  DESIGN.md  ARCHITECTURE.md  API_CONTRACTS.md  TEST_REPORT.md  README.md  .gitignore
├── backend/   server.py  requirements.txt  pytest.ini  .env (platform-managed)  .env.example
│   ├── core/        db.py (client, indexes, append-only audit helper)
│   ├── models/      base user hospital incident evidence acknowledgement verification decision restriction outcome audit
│   ├── seed/        hospitals.json scenarios.json seed.py
│   ├── simulation/  ground_truth.py (collection-name constant only)
│   └── tests/       conftest.py  unit/{test_models,test_data_rules,test_seed_and_indexes}.py
├── frontend/  package.json  craco.config.js  tailwind.config.js  .env (platform-managed)  .env.example
│   └── src/   App.js  index.js  index.css  styles/  components/  pages/  tests/  setupTests.js  components/ui/ (shadcn)
├── memory/    test_credentials.md  PRD.md
└── tests/     (scaffold, empty)
```
Planned (created in the step that first uses each file; no placeholder files):
```
backend/routes/ services/ uerp/ routing/ tests/{api,integration,safety,simulation}
frontend/src/api/
```
Scaffold adaptation: backend entry stays `backend/server.py` (supervisor-managed, port 8001); frontend is CRA + craco, JavaScript (not TypeScript), path alias `@/` → `src/`.

## 7. Design conventions
See DESIGN.md. Adopted tokens (Addendum 10.1): ink #080808, white #FFFFFF, muted #777777 (18px+ only), muted-strong #5F5F5F (small secondary text), line #EAEAEA, peach #F1D9BB, mint #BCECD2 (route/ETA and simulation only, never on a hospital), lavender #E7CCF3, sky #CAE7F2, brand-backdrop #F7E9FC. Font Lexend. Radii 12/20/28/999. Spacing 4px base.
Conflict resolutions C1–C9 adopted as written in the Addendum (pending user review). Original design.md also requires: no colour-only status, 44–48px touch targets, visible focus, loading/empty/error/disabled/success states, chart text summaries, no diagnostic interpretation of data.
Implemented in Step 02 (`frontend/src/styles/tokens.css`): all colours above as `--color-*`; `--font-sans` Lexend + system fallback (self-hosted @fontsource/lexend 400/500/600/700); type scale caption 12 / nav 11 / label 13 / body 15 / section 17 / metric 26 / title 22 (phone) – 26 (max, desktop); radii `--radius-small` 12, `--radius-card` 20, `--radius-large` 28, `--radius-pill` 999; spacing `--space-1..12` on a 4px base; `--shadow-lift` (soft); focus ring 2px ink, 2px offset; `--touch-target` 48px. Tailwind exposes them as `sa-*` (e.g. `bg-sa-ink`, `rounded-sa-card`, `text-sa-label`).
Components (`frontend/src/components/`): DemoBanner, AppShell (+ BareShell for /login), SideRail (≥1024px), BottomNav (<1024px, 6 items, Design omitted), PrimaryButton, SectionHeader, MetricCard, StateViews (LoadingState, EmptyState, ErrorState), EvidenceBadge (Addendum 10.3: text + glyph + fill + border, 12px radius, no mint).
Contrast (measured, WCAG): ink on white 20.03, peach 14.67, mint 15.32, lavender 13.67, sky 15.47, backdrop 17.18, line 16.65; white on ink 20.03; muted-strong on white 6.39, backdrop 5.48, line 5.31; muted on white 4.48 (fails 4.5 normal text → used only at 18px+, passes 3.0 large-text).

## 8. Database models
MongoDB, every document has `_id`, `created_at`, `version`. Idempotent upserts; per-document version for concurrency; no multi-document transactions assumed.
Collections: users, hospitals, incidents, evidence, acknowledgements, verification_requests, decisions, proposals, restrictions, outcomes, audit_events (append-only), processed_events (unique event_id), sim_ground_truth (simulator-only, name constant in simulation/ground_truth.py).
Implemented in Step 03 as Pydantic v2 models (`backend/models/`), all extending `BaseDocument` (`_id`↔`id` as str, `created_at` UTC, `version` ≥ 1, unknown fields rejected; `to_mongo()` / `from_mongo()`).
| Model | Key fields and rules |
|---|---|
| User | user_id (sign-in provider id), email, role (ADMIN, DISPATCHER, MEDICAL_CONTROL, HOSPITAL_COORDINATOR, AMBULANCE_VIEWER, PENDING — default PENDING = no access), hospital_id (required for coordinators), env. No password field. |
| Hospital | hospital_id `H-NN`, name, locality, lat/lng (Mumbai bounds), declared_capabilities[], participating, data_source (location provenance PUBLIC/SYNTHETIC), location_reference, synthetic_record=true |
| Incident | incident_id `INC-NNNN`, patient_ref `SYN-PT-NNNN`, scenario, priority (P1/P2/P3/UNKNOWN), observations{age_band, consciousness, breathing, chest_pain, major_bleeding, mechanism} each {value, status UNKNOWN/SUSPECTED/ASSESSED, source UNKNOWN/CALLER/DISPATCHER/CREW} defaulting to UNKNOWN (UNKNOWN must have no value; others need one; other keys rejected), completeness_pct computed, capability_requirements[], current_destination_id (null until a decision), ambulance_id `AMB-NN`, status, location |
| Evidence | incident_id, hospital_id, dimension (capability/reception/temporal/integrity), state (8 states), source (REGISTRY/PORTAL/PHONE_RECORDED/SYNTHETIC_FEED/DISPATCHER), reported_at, detail |
| Acknowledgement | ack_id, incident_id, hospital_id, evidence_source PORTAL/PHONE_RECORDED, response_type ACK/ACK_LIMITED/UNABLE_TO_CONFIRM, responder_ref, confirmed_at, valid_from < valid_until, limitations[] (required for ACK_LIMITED), status ACTIVE/REVOKED/SUPERSEDED, revoked_at_version (set exactly when REVOKED) |
| VerificationRequest | request_id, incident_id, hospital_id, output (6 outputs), rule_id R0–R6, reason, mandatory, status (PENDING/SENT/RESPONDED/NO_RESPONSE/CANCELLED). MANDATORY_PRE_ALERT ⇔ R1 ⇔ mandatory (SI-8) |
| Decision | decision_id, incident_id, from/to hospital, authorised_by {user_id, role DISPATCHER or MEDICAL_CONTROL only} (SI-1), rationale, consequences_shown |
| Proposal | proposal_id, incident_id, trigger, candidate_hospital_id, consequences, status PENDING/ACCEPTED/DECLINED/EXPIRED |
| Restriction | hospital_id, scope, capabilities_affected[], reported_at, active |
| Outcome | incident_id, arrival_at, handover_at, reception_as_expected, capability_mismatch, destination_changed, further_transfer, mismatch_reason, outcome_source |
| AuditEvent | event_id, actor, action, entity, before, after — inserted only via `core.db.append_audit` |
| ProcessedEvent | event_id |
Indexes (`core/db.py`, created on startup and by seed): unique users.user_id, hospitals.hospital_id, incidents.incident_id, acknowledgements.ack_id, acknowledgements(incident_id, hospital_id, version), verification_requests.request_id, decisions.decision_id, proposals.proposal_id, restrictions(hospital_id, version), outcomes.incident_id, audit_events.event_id, processed_events.event_id; plus lookup indexes on incidents.status, evidence(incident, hospital, dimension, version), decisions(incident, created_at), proposals(incident, status), audit_events.created_at.
Seeded (app database): hospitals 12, incidents 8, users 0, audit_events 20 (one SEED_INSERT per inserted record). The scaffold's empty `status_checks` collection still exists (unused, not dropped).

## 9. API contracts
See API_CONTRACTS.md (matches `/api/openapi.json`). Implemented in Step 04: health, clerk/config, me, users, users/{id}/role, incidents (list/create/read/patch), hospitals, hospital/requests, incidents/{id}/evidence (stub), audit, events, decisions (501 stub), WebSocket /api/ws.

## 10. Environment variable names only
Backend: MONGO_URL, DB_NAME, JWT_SECRET (now unused — sign-in is Emergent-managed, see D-06), ROUTING_MODE, OSRM_URL, DEMO_MODE, CORS_ORIGINS (scaffold), ADMIN_EMAIL (added in Step 04; first administrator).
Frontend: REACT_APP_BACKEND_URL (scaffold, required), REACT_APP_DEMO_MODE.
Templates: `backend/.env.example`, `frontend/.env.example` (names only).

## 11. Real vs simulated vs future
| Item | Status |
|---|---|
| OpenStreetMap tiles, OSRM public routing | Real (rate-limited public service; stored-route fallback) |
| Hospital registry `seed/hospitals.json` (12) | Names SYNTHETIC ("Synthetic Hospital A–L"); declared capabilities and participation SYNTHETIC; locations PUBLIC — each is the OpenStreetMap Nominatim point for a Mumbai locality (OSM node/way id in `location_reference`), not the location of any real hospital. No real hospital, no partnership. |
| Participation | SYNTHETIC: H-05 Chembur, H-07 Colaba, H-11 Borivali non-participating; other 9 participating |
| Incidents `seed/scenarios.json` (8) | SYNTHETIC: patient refs SYN-PT-0001..0008, no names or identifiers; observations synthetic. Locations: INC-0001–0003 PUBLIC OSM locality points (Goregaon, Kurla, Worli); INC-0004–0008 SYNTHETIC coordinates |
| Users | Real accounts via Google sign-in. Preview also holds 5 test accounts (`+clerk_test@example.com`, listed in memory/test_credentials.md), including one test ADMIN |
| Hospital readiness, capability availability, acks, restrictions | Simulated (none seeded yet) |
| Hospital acknowledgement portal | Functional simulation (real accounts, synthetic hospitals) |
| Telephone verification | Structured dispatcher entry (no real telephony) |
| Patient observations, traffic, monsoon closures, handovers | Simulated |
| Live hospital integrations, real telephony, live traffic, clinical validation, DPDP assessment | Future / deferred |

## 12. Implementation decisions
- D-01 Stack: React (JavaScript, CRA + craco) + FastAPI + MongoDB — Emergent default scaffold, matches Build Book. TypeScript not used (Build Book permits "match scaffold").
- D-02 Backend entry remains `backend/server.py`; modules will be added under `backend/` packages and wired from it.
- D-03 `/api/health` pings MongoDB and returns `status: OK` or `DEGRADED`.
- D-04 `.env` files remain platform-managed (the scaffold keeps them for preview); `.env.example` templates hold names only and are explicitly tracked.
- D-05 Frontend template adds REACT_APP_BACKEND_URL (required by scaffold for every API call) and REACT_APP_DEMO_MODE beyond the six listed backend names — justification: the frontend cannot reach the backend without the first; the second lets the banner be config-driven.
- D-06 RESOLVED — sign-in is Emergent-managed Google sign-in (user choice). First administrator: sanikachougule18@gmail.com (via ADMIN_EMAIL in Step 04). Everyone else starts as PENDING (no access) until an admin assigns a role (and hospital for coordinators). Consequence for Step 03: Build Book's "seed demo users with passwords" is not applied — no users and no passwords are seeded; JWT_SECRET is unused.
- D-07 RESOLVED
- D-08 Step 02 extra file justifications: `components/navItems.js` (single nav list shared by SideRail and BottomNav), `pages/ScreenPending.jsx` (one empty-state page reused for all not-yet-built routes, avoids six placeholder files), `pages/Login.jsx`, `src/setupTests.js` (Jest polyfills for React Router 7), `package.json` `jest.moduleNameMapper` (Jest 27 cannot resolve `react-router/dom` package export). No dependency added other than @fontsource/lexend. Unit tests use React's own `act` + `react-dom/client` instead of adding @testing-library.
- D-09 `/` redirects to `/console`; the Step 01 health smoke page was removed (endpoint `/api/health` kept). `/design` stays in the rail marked "dev"; remove or gate before production (Step 12).
- D-10 Ambulance and Inspector nav links point to `/ambulance/unassigned` and `/inspector/unselected` until real IDs exist (Steps 06–07).
- D-11 Removed the scaffold's Google Fonts (Inter) link from `public/index.html` — no runtime font CDN.
- D-12 Banner is part of the fixed page frame (never scrolls away); content scrolls inside `#main-content`.
- D-13 REPORTED badge now has a 1px `--color-muted-strong` border (user request) so it differs from EXPIRED (no border) in greyscale. Deviation from Addendum 10.3 "Sky" fill-only, approved by user.
- D-14 Hospital names are synthetic ("Synthetic Hospital A (Parel)" …) per the approved plan; `data_source` labels the coordinate provenance. Coordinates were checked against OpenStreetMap Nominatim during Step 03 (one query per locality).
- D-15 Capability vocabulary (models/base.py): EMERGENCY_GENERAL, TRAUMA_CENTRE, CATH_LAB, STROKE_UNIT, CT_SCAN, NEUROSURGERY, ICU, BURNS_UNIT, PAEDIATRIC_EMERGENCY, OBSTETRIC_EMERGENCY, REPLANTATION_SURGERY (declared by no hospital, used for the no-suitable-destination scenario).
- D-16 Seed is insert-only (`$setOnInsert` by business key): rerunning never changes or duplicates records; editing a seed file does not update existing records. Seed writes an audit event only when it inserts.
- D-17 `server.py` now uses `core/db.py`; the scaffold's sample `/api/status` routes were removed.
- D-18 Unit tests that touch MongoDB use a separate database `<DB_NAME>_unit_test_seed` (guarded) and drop only that database.
- D-19 Step 04 structure: `clerk_auth.py` (Emergent-managed Clerk, copied as provided) replaces the Build Book's `core/security.py` (no JWT minting or password hashing in the app). `core/rbac.py` (roles from the database on every request, first sign-in creates the user as PENDING or ADMIN via ADMIN_EMAIL), `core/errors.py` (error format), `core/events.py` (POST /api/events), `core/realtime.py` (WebSocket hub), `services/audit_service.py`, `routes/{auth,incidents,hospitals,records,ws}.py` (`records.py` groups evidence stub, audit and the decisions stub). New collection `incident_events` (accepted event log with a unique incident+hospital+version index) because the Evidence collection is written only by the Step 07 engine.
- D-20 POST /api/auth/login is not built: sign-in happens in Clerk's own screens; GET /api/me is the server-side identity check.
- D-21 WebSocket path is `/api/ws?token=` (ingress only forwards /api). It works through the preview ingress (verified), so no polling fallback. Single backend worker, so the in-process hub is enough for the demo.
- D-22 Every pytest run uses `<DB_NAME>_pytest` (set in tests/conftest.py before any import); API tests replace Clerk with a fake-user override. The testing agent's `backend/tests_live/` suite uses real Clerk dev tokens against the preview URL.
- D-23 Audit entries written by tests on the app database (test users' sign-ins, role changes, events) stay in `audit_events`, because the audit store is append-only by design.
- D-24 Step 05 ETA: `routing/stored_adapter.py` straight-line distance × 1.35 at an assumed 20 km/h, shown as a range (×0.8–×1.25) and always labelled "stored estimate, not a road route, not live traffic". OSRM replaces it in Step 09.
- D-25 Candidates use a minimal clinical policy filter in `routes/console.py` (declared capabilities must include every authorised requirement; no requirement = all hospitals with general emergency care; empty set = ABSTAIN R0). Evidence labels on candidates are a fixed UNKNOWN stub until Step 07.
- D-26 Incident IDs come from a monotonic `counters` document and are never reused; timeline history is filtered to the incident's own lifetime. IDs INC-0009..0012 were consumed by tests, so the next real incident is INC-0013.
- D-27 Incident edit after creation covers observations and capability requirements (PATCH); scenario/priority/ambulance/location are set at creation only (priority patchable via API, no UI yet).
- D-28 Live refresh: `hooks/useLiveUpdates.js` (WebSocket, falls back to 3 s refetch while disconnected). Open editors keep their draft on live refresh and show a notice if the incident changed underneath; saving then gets 409 VERSION_CONFLICT.
- D-29 Map: react-leaflet 5 + leaflet 1.9.4, OSM tiles with attribution, circle markers (no green). Falls back to a coordinate list only after 6 tile errors with no tile loaded. design.md received (upload "design (1).md") and inserted verbatim as DESIGN.md Part 1 between BEGIN/END markers; byte-identical to the upload (SHA-256 860fd186…d6e1). All Addendum 10.1 hex values match the original. Original gives radius-card 18–22px and radius-large 26–30px as suggestions; the Addendum fixes them at 20px and 28px (within range).
- D-37 Step 07 engine (`uerp/evidence_engine.py`, pure, injected clock): four dimensions per hospital. Capability: registry declaration = REPORTED (E-CAP-1), missing = UNKNOWN (E-CAP-0), restriction hitting a required capability or a feed report of unavailability = CONFLICTING (E-CAP-2/3). Reception: none/silence UNKNOWN (E-REC-0/1), revoked (E-REC-2), unable-to-confirm UNKNOWN (E-REC-3), expired at valid_until inclusive (E-REC-4), not started REPORTED (E-REC-5), later general restriction or feed "unavailable" = CONFLICTING (E-REC-6), valid ack ACKNOWLEDGED (E-REC-7), feed/restriction with no ack REPORTED (E-REC-8/9/10). Temporal E-TMP-0..6 (arrival-window coverage). Integrity E-INT-0..3 (revocation outranks older records; two active records conflict). Overall = reception plus any REVOKED/CONFLICTING/EXPIRED dimension, by precedence; registry capability alone never raises the label. Not-covered ack displays "Acknowledged — arrival window not covered", decision_state REPORTED. Cached input → CACHED with age unless REVOKED/CONFLICTING/EXPIRED.
- D-38 Engine inputs: acknowledgements, active restrictions, and incident events of type REPORT (payload dimension/claim/capability/detail via POST /api/events) and NO_RESPONSE. Arrival window = the one fixed when the reception request was sent, else stored estimate from now. `uerp/exception_protocol.py` holds the pure ack/limitation/unable/phone/revocation/restriction/no-response/affected-incident rules used by `services/ack_service.py`. ACK_DEFAULT_VALIDITY_MIN raised to 60 (synthetic).
- D-30 Step 06 manual reception request (justified addition): `POST /api/incidents/{id}/reception-requests` (dispatcher, participating hospitals only, one open request per hospital) so the portal can be exercised before the Step 08 engine. Stored in `verification_requests` with origin DISPATCHER and no rule/output; never the mandatory pre-alert. Departure never waits for it (SI-2).
- D-31 Versions are server-set. Client sends `based_on_version` = the latest acknowledgement-or-revocation version it saw (`response_version`, 0 if none); anything else → 409 STALE (SI-4). New version = next per-(incident, hospital) version in `incident_events`, shared with NO_RESPONSE and RESTRICTION notices. Duplicate `event_id` → no-op.
- D-32 Portal responder reference = the signed-in coordinator (`HOSPITAL_COORDINATOR:<user id>`); phone verifications require the hospital desk/role spoken to plus the recording dispatcher id. Validity window default 30 min (`uerp/params.py`, synthetic). Responses are refused for non-active incidents.
- D-33 NO_RESPONSE job: in-process asyncio loop every 10 s; requests past `response_due_at` (3 min, synthetic) become NO_RESPONSE with an incident event + audit + push. It never creates or changes an acknowledgement (SI-5); late responses are still accepted.
- D-34 Reception display state for Step 06 (`reception_state`): REVOKED, UNABLE_TO_CONFIRM → Unknown, past valid_until → EXPIRED, inside window → ACKNOWLEDGED, computed server-side at read time. Console candidate evidence badges stay the Step 07 stub; a separate "Latest hospital response" line shows the record.
- D-35 Ambulance view `/ambulance/AMB-NN`: any AMBULANCE_VIEWER, DISPATCHER, MEDICAL_CONTROL or ADMIN may view any ambulance (synthetic demo; no per-crew binding). No observations or patient reference are sent. Offline shows last known data from localStorage with a CACHED badge and age.
- D-36 Navigation is role-scoped: console for DISPATCHER/MEDICAL_CONTROL/ADMIN, hospital portal for coordinators, ambulance view for viewers and operations roles; `/` routes each role to its home; console/incident screens show "Not available for your role" to others.


## 13. Task statuses (mirror of TASKS.md)
| Step | Task | Status |
|---|---|---|
| 01 | Project setup, documentation, architecture | VERIFIED (approved by user) |
| 02 | Design system and application shell | VERIFIED (approved by user) |
| 03 | Database, schemas, synthetic datasets | VERIFIED (approved by user) |
| 04 | Backend foundation and API contracts | VERIFIED (approved by user) |
| 05 | Dispatcher console and incident management | VERIFIED (approved by user) |
| 06 | Hospital portal and ambulance status | VERIFIED (approved by user) |
| 07 | Evidence-Aware Reception Engine | IN PROGRESS (built, unit/API tested; browser walk-through and testing agent pending) |
| 08–12 | — | NOT STARTED |

## 14. Files created and modified
Step 01 created: brain.md, TASKS.md, DESIGN.md, ARCHITECTURE.md, API_CONTRACTS.md, TEST_REPORT.md, backend/.env.example, frontend/.env.example.
Step 02 created: frontend/src/styles/tokens.css, styles/base.css, components/{DemoBanner,AppShell,SideRail,BottomNav,PrimaryButton,SectionHeader,MetricCard,StateViews,EvidenceBadge}.jsx, components/navItems.js, pages/{DesignGallery,ScreenPending,Login}.jsx, src/setupTests.js, src/tests/{EvidenceBadge,contrast,AppShell}.test.js.
Step 02 modified: frontend/src/App.js (router), src/index.js (font + token imports), src/index.css (removed scaffold body font), tailwind.config.js (sa-* tokens), public/index.html (title, removed Inter CDN), package.json (@fontsource/lexend, jest moduleNameMapper).
Step 06 created: backend/uerp/{__init__,params}.py, services/ack_service.py, routes/{acknowledgements,ambulance}.py, tests/api/test_reception.py; frontend/src/pages/{HospitalPortal,AmbulanceStatus}.jsx, components/{RequestCard,RequestActions,RestrictionForm,ResponseSummary,AmbulanceView}.jsx, hooks/usePortalAction.js, tests/AmbulanceView.test.js. Testing agent added backend/tests_live/test_live_reception.py.
Step 06 modified: backend/server.py (routers + NO_RESPONSE job), models/{verification,acknowledgement,restriction,audit,__init__}.py, routes/{hospitals,console}.py, tests/api/test_api.py, tests_live/test_live_clerk_rbac.py (request keys); frontend App.js (routes, role home, OpsOnly guard), navItems.js (role-scoped items, homeFor), PrimaryButton.jsx (SecondaryButton), CandidateCard.jsx, Console.jsx, IncidentDetail.jsx, IncidentEditors.jsx (CapabilityPicker legend/idPrefix), useLiveUpdates.js, constants/saarthi.js, tests/AppShell.test.js.
Step 05 created: backend/routing/{__init__,stored_adapter}.py, routes/console.py, tests/api/test_console.py; frontend/src/pages/{Console,IncidentDetail,IncidentForm}.jsx, components/{IncidentCard,CandidateCard,MapView,ObservationLabel,IncidentEditors}.jsx, hooks/useLiveUpdates.js, constants/saarthi.js, tests/ConsoleCards.test.js. Testing agent added backend/tests_live/test_live_console.py.
Step 05 modified: backend/server.py (console router), routes/incidents.py (monotonic ID counter), tests/conftest.py (one test DB per pytest worker), tests/api/{conftest,test_api}.py; frontend App.js (routes), index.js (leaflet css), navItems.js, package.json (leaflet 1.9.4, react-leaflet 5.0.0).
Step 04 created: backend/clerk_auth.py, core/{rbac,errors,events,realtime}.py, services/{__init__,audit_service}.py, routes/{__init__,auth,incidents,hospitals,records,ws}.py, tests/api/{__init__,conftest,test_api}.py; frontend/src/components/auth/{ClerkAuthProvider,AuthGate}.jsx, src/api/client.js, src/pages/UsersAdmin.jsx; /app/auth_testing.md. Testing agent added backend/tests_live/test_live_clerk_rbac.py.
Step 04 modified: backend/server.py (routers, error handlers, OpenAPI under /api), core/db.py (incident_events index), models/audit.py (ProcessedEvent incident/hospital/outcome), tests/conftest.py (separate _pytest DB), tests/unit/test_seed_and_indexes.py; frontend App.js (Clerk provider, /sign-in, /sign-up, auth gate, /admin/users), pages/Login.jsx (Clerk SignIn/SignUp), components/{SideRail,BottomNav,navItems}, tests/AppShell.test.js, package.json (@clerk/react 6.17.0); backend/.env.example (ADMIN_EMAIL); memory/test_credentials.md.
Step 03 created: backend/core/{__init__,db}.py, backend/models/{__init__,base,user,hospital,incident,evidence,acknowledgement,verification,decision,restriction,outcome,audit}.py, backend/seed/{__init__.py,hospitals.json,scenarios.json,seed.py}, backend/simulation/{__init__,ground_truth}.py, backend/tests/{__init__,conftest}.py, backend/tests/unit/{__init__,test_models,test_data_rules,test_seed_and_indexes}.py.
Step 03 modified: backend/server.py (uses core/db; scaffold /api/status removed), frontend/src/components/EvidenceBadge.jsx (REPORTED border).
Step 01 follow-up modified: DESIGN.md (Part 1 filled with original design.md verbatim).
Step 01 modified: README.md (rewritten), .gitignore (env template rules), backend/server.py (added GET /api/health), frontend/src/App.js (replaced scaffold splash with health smoke page).

## 15. Actual test results
See TEST_REPORT.md. Step 01: `GET /api/health` → HTTP 200 `{"status":"OK","database":"OK",...}` on localhost:8001 and on the external preview URL; preview page `/` rendered the response (Playwright screenshot).
Step 02: Jest 25/25 passed (EvidenceBadge 11, contrast 1, AppShell 13). Testing agent iteration_1: frontend 100% (banner on 9 routes, rail/bottom-nav breakpoints, no horizontal scroll at 375/320, Tab order + focus ring, Lexend computed, zero console errors).
Step 03: pytest backend/tests/unit 23/23 passed; seed run twice (12/8 inserted, then 0/0 inserted, counts unchanged); Jest 25/25 after badge change.
Step 04: pytest backend/tests 47/47 (unit 23 + api 24); testing agent iteration_2: live Clerk suite 18/19 then 19/19 after fixes, frontend 100%; curl transcript with a real Clerk token (TEST_REPORT.md); Jest 25/25.
Step 05: pytest 51/51 (run twice); live suite tests_live 25 passed, 1 skipped; Jest 27/27; testing agent iteration_3 backend 7/7, frontend all requested flows pass, 4 findings fixed.
Step 06: pytest 63/63; Jest 31/31; testing agent iteration_4: live reception suite 7/7, live regression 32 passed / 1 skipped, frontend all requested flows pass; 2 UI findings + 3 suggestions fixed afterwards (see TEST_REPORT.md).

## 16. Verified screens
- `/design` greyscale badge gallery after the REPORTED border change (Step 03).
- `/sign-in` (Clerk, Continue with Google) at 1920 and 375; signed-out `/console` redirects to `/sign-in`; signed-in shell with email/role; Access pending screen; `/admin/users` (testing agent, Step 04).
- `/console?incident=INC-0002` at 1920 (map, destination, route card, 4 cath-lab candidates, live) and 768; `/incidents/INC-0001` at 1920 and 768 (six Unknown labels, requirements editor). No horizontal scroll at either width (Step 05).
- `/design` at 1920×800 and 375×800 (normal and greyscale); `/hospital` at 375; `/ambulance/unassigned` at 1920. All show banner; no horizontal scroll.
- Step 06: `/hospital` as coordinator (H-01) at 375 before and after acknowledge-with-limitations → revoke (scrollWidth 375); `/console?incident=INC-0013` at 1920 showing REVOKED latest response and the revocation alert; `/ambulance/AMB-31` at 375 online (no form controls) and offline (Offline + Cached · age badge).

## 17. Known bugs
No functional bugs. Open observations:
- Resolved in Step 03: REPORTED vs EXPIRED in greyscale (REPORTED now bordered). REPORTED (grey border) and ACKNOWLEDGED (ink border) both have a light fill with a solid border in greyscale; they differ by border darkness, glyph and text.
- Phone layout has no SAARTHI wordmark (brand is in the desktop rail only). Demo banner wraps to 3 lines at 375/320px.
- `/design` is reachable on phones only by URL (by design).
- Step 04: all testing-agent findings fixed (coordinator without hospital 500 → 403; event_id replay across hospitals → 409; Clerk lookups moved off the event loop; WebSocket re-checks role on every push; /admin/users guarded on the client and reachable from the phone bottom bar; Access pending card visible with a Sign out button). Remaining notes: FastAPI `on_event` deprecation warning (harmless); the preview sign-in card shows Clerk's "Development mode" footer (production uses live keys).
- Step 06 open items: service restrictions can be reported but not yet lifted or expired (they stay active); the ambulance view always shows "None recorded" for destination until decisions exist (Step 09); a concurrent system event (NO_RESPONSE/RESTRICTION) can take a version at the same moment as an acknowledgement, which is then refused as STALE and must be resent (rare, safe).

## 18. Deployment status
Preview running at the platform preview URL (in `frontend/.env` REACT_APP_BACKEND_URL). Not deployed to production. Production deploy is a user-initiated action on Emergent and consumes credits; not attempted in Step 01.

## 19. Exact next action
Step 07 (paused by user for wrap-up): finish verification — browser walk-through of the Inspector while an acknowledgement is expired, revoked and made conflicting through the portal (needs a short validity choice on the portal; currently API only), then testing agent, then user approval. Next after that: Step 08 — Selective Verification Engine.

## 20. Decision history (date-free)
| Decision | Reason | Approved by |
|---|---|---|
| Use Emergent React + FastAPI + MongoDB scaffold | Supported default; matches Build Book | Build Book Step 01 instruction |
| JavaScript instead of TypeScript | Match scaffold | Approved plan (assumption list) |
| Prompt-gated execution, Step 01 only | User paused plan execution and issued Prompt 01 | User |
| No time fields anywhere | User instruction | User |
| DESIGN.md Part 1 = uploaded design.md verbatim | Prompt 01 Step C | User (upload) |
| Step 01 approved | Acceptance criteria met | User |
| Unit tests without @testing-library | Prompt 02 limits new dependencies to @fontsource/lexend | Agent (justified, D-08) |
| Step 02 approved | Acceptance criteria met | User |
| Emergent-managed Google sign-in; first admin sanikachougule18@gmail.com | Replaces Build Book demo-password accounts | User |
| REPORTED badge gets a thin border | Greyscale distinction from EXPIRED | User |
| Step 03 approved | Acceptance criteria met | User |
| Step 04 approved | Acceptance criteria met | User |
