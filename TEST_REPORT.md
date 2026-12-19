# TEST_REPORT.md — SAARTHI
Actual results only. Never planned or predicted results. Failures are recorded as failures.

## Implemented functionality

### Login-Free Demo Mode & Vercel Production Deployment
| Check | Method | Result |
|---|---|---|
| Backend full suite + demo mode RBAC | `pytest tests -q` (incl. `tests/api/test_demo_mode.py`) | **151/151 PASS**: verifies `DEMO_MODE=false` default enforces HTTP 401; `DEMO_MODE=true` returns `demo_mode: true` on `/api/clerk/config`, authenticates default `DISPATCHER` on `/api/me` and `/api/incidents`, enforces RBAC across `HOSPITAL_COORDINATOR` (`H-01`), `AMBULANCE_VIEWER`, and `MEDICAL_CONTROL`, and rejects `ADMIN` escalation |
| Frontend full suite + demo mode switcher | `CI=true npm test -- --watchAll=false` (incl. `DemoMode.test.js`) | **10 suites, 41/41 PASS**: verifies `DemoAuthProvider` bypasses Clerk without invoking `useAuth()`, hides `<UserButton />`, renders role switcher, and navigates to `/hospital` and `/ambulance/AMB-02` on role switch |
| Production frontend build | `npm run build` (`craco build`) | **PASS** — `220.76 kB` JS + `18.12 kB` CSS gzip |
| Vercel production deployment | `npx vercel@latest deploy --prod --yes` | **READY** — `https://saarthi-route.vercel.app` (`dpl_55DUv1ASpLof3q6wfnrWSFGh2mzw`) |
| Live unauthenticated frontend & auth-free API checks | `requests.get` against `https://saarthi-route.vercel.app` | **PASS** — HTTP 200 on `/`, `/console`, `/hospital`, `/ambulance/AMB-02`, `/evaluation`, `/outcomes`, `/api/clerk/config` (`demo_mode: true`), and `/api/me` for `DISPATCHER`, `HOSPITAL_COORDINATOR` (`H-01`), and `AMBULANCE_VIEWER` |
| Live DB-backed Vercel routes (11/11 endpoints) | `requests` against `https://saarthi-route.vercel.app` (unauthenticated) | **11/11 PASS** — `/api/health` (`200`, `database: OK`), `/api/clerk/config` (`200`, `demo_mode: true`), `/api/me` (`200`), `/api/incidents` (`200`, 8 seeded incidents), `/api/console/summary` (`200`), `/api/incidents/INC-0002/{evidence,verification,proposals}` (`200`), `/api/hospital/requests` (`200`, `H-01`), `/api/ambulance/AMB-02/status` (`200`, `INC-0002`), `POST /api/simulation/run` (`201`, `seed=42`, 14 scenarios) |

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

### Step 12 — Deployment and final verification (VERIFIED — documented local fallback, pending final approval)
**Cloud deployment note:** Production cloud deployment (Emergent Deploy / cloud hosting) requires user-initiated hosting approval and/or credits and cannot be executed from this local Windows environment. No public URL is claimed or invented. Production build and live local target verification passed as the documented fallback:

| Check | Result | Evidence |
|---|---|---|
| `.env.example` templates (names only, no secrets) | **PASS** | `backend/.env.example` (10 names), `frontend/.env.example` (2 names), `.env` gitignored |
| Frontend production build (`craco build`) | **PASS** | Compiled cleanly: `219.69 kB` JS + `18.12 kB` CSS (gzip) in `frontend/build/` |
| Idempotent database seed (`python -m seed.seed` ×2) | **PASS** | Run 1 & Run 2: `inserted: 0`, `already_present: 12` hospitals / `8` incidents, counts unchanged |
| `GET /api/health` on live local target (`127.0.0.1:8001`) | **PASS** | HTTP 200, `status=OK`, `database=OK` |
| `GET /api/clerk/config` | **PASS** | HTTP 200, `enabled=True` (`Saarthi_Local`) |
| Auth & RBAC (unauthenticated 401, per-role `/api/me`, wrong role 403) | **PASS** | Unauth → 401; Dispatcher → 200 (`DISPATCHER`); Coordinator → 200 (`HOSPITAL_COORDINATOR`, `H-01`); Coordinator → `/api/incidents` → 403 |
| `GET /api/incidents` | **PASS** | HTTP 200, `8` seeded incidents |
| `GET /api/incidents/INC-0002/evidence` | **PASS** | HTTP 200, `computed=True`, `4` permitted hospitals |
| `GET /api/incidents/INC-0002/verification` | **PASS** | HTTP 200, R1 mandatory pre-alert + `communication_workload=1` |
| `GET /api/incidents/INC-0002/proposals` | **PASS** | HTTP 200, `stability.state=PRESERVE` |
| `GET /api/routing/INC-0002` | **PASS** | HTTP 200, stored-route fallback + stops list |
| `POST /api/simulation/run` (`seed=42` ×2) | **PASS** | HTTP 201/201, `identical=True` across both runs |
| README run/deploy/recover & final limitations | **PASS** | Updated `README.md` with full instructions, real-vs-simulated-vs-future table, and final statement of limitations |

### Step 11 — Integration, adversarial testing and bug fixes (VERIFIED — approved by user)
Command: `cd backend && .venv\Scripts\python.exe -m pytest tests -q` → **148 passed, 0 failed** (50.34s).
Command: `CI=true npm --prefix frontend test -- --watchAll=false` → **9 suites, 39 passed, 0 failed**.

| Test group | Suite(s) | Result |
|---|---|---|
| Unit | `tests/unit/` (models, data rules, seed/indexes, evidence engine 27, exception protocol 4, verification engine 13, stability & routing 8) | **75/75 PASS** |
| API | `tests/api/` (auth/RBAC/events, console, reception, evidence API, verification API, decisions/SI-1 API, outcomes & simulation API) | **54/54 PASS** |
| Simulation | `tests/simulation/test_simulation.py` (reproducibility, SI-7 isolation, 14 injectors, hand-computed metrics, reconciliation) | **5/5 PASS** |
| Safety & Concurrency | `tests/safety/test_safety_invariants.py` (SI-1..SI-10 + simultaneous revoke/ack, 15x duplicate storm, out-of-order replay) | **13/13 PASS** |
| End-to-End Integration | `tests/integration/test_e2e_unknown_condition.py` (unknown condition → broad set → selective verification → human decision → ACK_LIMITED → disruption → revoke → proposal → human accept → ambulance update → outcome → reconciliation) | **1/1 PASS** |
| Frontend Component & Contrast | `frontend/src/tests/` (9 Jest suites) | **39/39 PASS** |

**Defect caught and fixed during Step 11:**
- `backend/services/ack_service.py`: Simultaneous `revoke` and `record_response` against the same `based_on_version` previously raced and both returned HTTP 200. Fixed with per-`(incident_id, hospital_id)` `asyncio.Lock` serialization; re-verified `[200, 409]` deterministically.

**Experimental target checks (`seed=42`, 14 adversarial scenarios, honest results):**
| Target | Measured (UERP 2.0) | Status |
|---|---:|---|
| Zero software-imposed departure delays | `0.0 min` (vs B3 `41.0 min`) | **MET** |
| Zero unauthorised automatic rerouting | `0` (vs B2 `1`, B4 `1`) | **MET** |
| Zero expired/revoked/conflicting acks shown as current | `0` (vs B2 `4`, B3 `2`, B4 `3`) | **MET** |
| Zero invalid event overwrites in concurrency scenarios | `0` (verified by simultaneous revoke/ack, 15x dup storm, v1..v4 replay after v5 revoke) | **MET** |
| Fewer non-mandatory verification requests than B5 | `16` vs B5 `60` | **MET** |
| Fewer avoidable mismatches than all baselines | `3` vs B1 `8`, B2 `8`, B3 `5`, B4 `8`, **B5 `3`** | **PARTIAL / TIED B5** — beats B1–B4, ties B5 (the remaining 3 mismatches are inherently unobservable failures without live hospital feeds: `incorrect_data`, `hospital_non_response`, `untracked_demand`) |

**UI & Privacy Audit:**
- Codebase scan of `frontend/src/` (non-test files) for `guaranteed`, `reserved`, `admitted`, `confirmed bed`, `ready`: **0 violations** (SI-9).
- Secrets & personal-data scan across tracked backend/frontend/seed files: **0 secrets**, **0 Aadhaar/ABHA/health-id fields** (SI-10).
- Hospital coordinator minimum-necessary data verified in `test_e2e_unknown_condition.py` (no observation values, no `patient_ref`).

### Step 10 — Outcome reconciliation, simulation and evaluation (VERIFIED — approved by user)
| Check | Method | Result |
|---|---|---|
| Simulation, SI-7 & reconciliation tests | `pytest tests/simulation/test_simulation.py` | **5/5 PASS**: `seed=42` reproduced identically across two runs (14 scenarios, 6 strategies); SI-7 isolation verified across all `uerp/*.py`, `services/*.py`, and `simulation/baselines.py` (zero `simulation.ground_truth` / `sim_ground_truth` / `true_acceptance` references); all 14 failure injectors trigger and observable snapshots strip all hidden ground-truth fields; hand-computed tiny scenario metrics exact; `uerp/reconciliation.py` classifications (`RECONCILED_AS_EXPECTED`, `EVIDENCE_VS_OUTCOME_MISMATCH`, `MISMATCH_UNDER_UNCERTAINTY`) |
| Outcomes & Simulation API | `pytest tests/api/test_outcomes_and_simulation_api.py` | **2/2 PASS**: `POST/GET /api/outcomes` + 409 duplicate + RBAC; `POST /api/simulation/run` + `GET /api/simulation/results` + seed=42 reproducibility + RBAC |
| Full suites | pytest / Jest | Local `pytest tests -q`: **134/134 PASS** (44.64s). Local Jest: **9 suites, 39/39 PASS** (incl. `Step10Screens.test.js`: accessible `<th scope="col">` table, Limitations panel, text summary, outcome form/list, no guarantee wording). Browser screenshots skipped per user instruction. |

Actual measured results (`seed=42`, 14 adversarial failure-injector scenarios, verified `IDENTICAL: True` across two consecutive runs):
| Strategy | Avoidable mismatches | Non-mandatory workload | Total requests | Departure delay (min) | Unauthorised changes | Invalid evidence | Decision changes | Time-to-care proxy (min) | Worst-case outcome |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| B1 — Nearest permissible | 8 | 0 | 0 | 0.0 | 0 | 0 | 1 | 33.0 | AVOIDABLE_MISMATCH (SCEN-05-expired_ack) |
| B2 — Capability + reported | 8 | 0 | 0 | 0.0 | 1 | 4 | 1 | 34.5 | AVOIDABLE_MISMATCH (SCEN-05-expired_ack) |
| B3 — Telephone top choice | 5 | 13 | 13 | 41.0 | 0 | 2 | 4 | 30.8 | AVOIDABLE_MISMATCH (SCEN-04-hospital_non_response) |
| B4 — Digital ack + expiry | 8 | 26 | 26 | 0.0 | 1 | 3 | 1 | 34.5 | AVOIDABLE_MISMATCH (SCEN-05-expired_ack) |
| B5 — Verify all candidates | 3 | 60 | 73 | 0.0 | 0 | 0 | 6 | 25.9 | AVOIDABLE_MISMATCH (SCEN-04-hospital_non_response) |
| **PROPOSED — UERP 2.0** | **3** | **16** | **29** | **0.0** | **0** | **0** | **7** | **25.1** | AVOIDABLE_MISMATCH (SCEN-04-hospital_non_response) |

Note on honest limitations: UERP 2.0 ties B5 at 3 avoidable mismatches (remaining 3 are inherently unobservable failures without live hospital integration: `incorrect_data`, `hospital_non_response`, `untracked_demand`) while reducing non-mandatory verification workload from 60 (B5) to 16 with 0.0 min software-imposed departure delay, 0 unauthorised destination changes, and 0 invalid evidence usage. Large-scale Monte Carlo evaluation is marked DEFERRED in TASKS.md.

### Step 09 — Decision Stability and routing integration (VERIFIED — approved by user)
| Check | Method | Result |
|---|---|---|
| Stability & Routing unit tests | `pytest tests/unit/test_stability_and_routing.py` | **8/8 PASS**: `PRESERVE` when no material change; `REASSESSMENT_PROPOSED` on `REVOKED`/`EXPIRED`/`CONFLICTING`, ETA worsening > `ETA_CHANGE_MATERIAL_MIN` (5.0 preserves, 6.0 proposes), capability requirement change, and alternate `ACKNOWLEDGED` with capability advantage; consequences (`eta_delta_min`, `evidence_delta`, `pre_alert_resend_needed`, `previous_hospital_notice_needed`); `ABSTAINED` when no safe alternate; `ESCALATED`; purity & determinism; `StoredAdapter` polyline + `"simulated disruption"` multiplier; `route_with_fallback` falls back to `STORED_FALLBACK` (`"Route source: stored estimate (OSRM fallback)"`) when OSRM unreachable |
| Safety & Decision API tests (SI-1, SI-2, SI-8) | `pytest tests/api/test_decisions_api.py` | **5/5 PASS**: AST scan proves ONLY `services/decision_service.py` writes `current_destination_id` across `routes/`, `services/`, `core/`, `uerp/`, `routing/`; 50-event `POST /api/events` storm produces 0 destination changes; unauthorised roles (`HOSPITAL_COORDINATOR`, `AMBULANCE_VIEWER`, `ADMIN`, `PENDING`) get 403; disruption produces `PENDING` proposal without changing destination; accepting proposal writes `Decision` + `DESTINATION_DECISION_AUTHORISED` audit + new R1 `MANDATORY_PRE_ALERT` and updates `/api/ambulance/{id}/status` ONLY after acceptance; zero-alternate incident (`INC-0004`) yields `ABSTAINED` and `/escalate` preserves destination |
| Full suites | pytest / Jest | Local `pytest tests -q`: **127/127 PASS** (45.59s). Local Jest: **8 suites, 37/37 PASS** (incl. `DecisionPanel.test.js`: proposal consequences, Accept/Decline handlers, no guarantee wording). Browser screenshots skipped per user instruction. |

### Step 08 — Selective Verification Engine (VERIFIED)
| Check | Method | Result |
|---|---|---|
| Rule table unit tests | `pytest tests/unit/test_verification_engine.py` | **13/13 PASS**: R0 abstain+escalate; R1 mandatory pre-alert always present even in R5-heavy and R6 short-window scenarios (SI-8); R2 escalate on REVOKED/CONFLICTING/EXPIRED even when window short; R3 verify-first at exact latency boundary; R4 optional follow-up at exact `ETA_DELTA_MATERIAL_MIN` boundary (5.0 included, 5.1 → R5); R5 dominated/no-advantage/acknowledged; R6 short window abstains & preserves destination; unknown condition broad set; no-participating-hospitals telephone guidance; determinism, purity, no forbidden wording, no async/sleep/await |
| Verification API & SI-2/SI-8 | `pytest tests/api/test_verification_api.py` | **4/4 PASS**: `GET /api/incidents/INC-0002/verification` returns R1 + R3 + R5 + workload counter; `POST /api/incidents/INC-0002/verification` creates R1 + actionable requests + audit events idempotently without waiting; R0 (`INC-0005`), R6 (`remaining_window_min=1`), RBAC (coordinator 403, medical control GET 200 / POST 403); AST/source scan proves no sleep/wait or `current_destination_id` mutation |
| Full suites | pytest / Jest | Local `pytest tests -q`: **114/114 PASS** (33.53s). Local Jest: **7 suites, 36/36 PASS** (incl. `VerificationQueue.test.js`: R1 pre-alert, workload counter, R5 toggle, Record phone verification form, dispatch button never disabled by pending verification — SI-2) |
| Live JSON check | `GET /api/incidents/INC-0002/verification` | **PASS** — 4 candidates (`H-02`, `H-03`, `H-01`, `H-09`), `communication_workload: 1` (`H-02` `VERIFY_FIRST · R3` + `MANDATORY_PRE_ALERT · R1`; `H-03`/`H-01`/`H-09` skipped as `NO_ROUTINE_VERIFICATION · R5`). Chrome browser screenshots skipped per user instruction. |

### Step 07 — Evidence-Aware Reception Engine (VERIFIED — approved by user)
| Check | Method | Result |
|---|---|---|
| Engine table tests | `pytest tests/unit/test_evidence_engine.py` | **27/27 PASS**: all seven display states reached; expiry at the exact boundary (and one second before); arrival window not covered → decision REPORTED; revoked then older ack stays revoked; newer ack restores; superseded ignored; conflicting sources; restriction contradicts capability; cached labelled with age and never hides revocation/expiry; unknown stays unknown; other-incident ack out of scope; purity (same output, inputs unmutated, no DB/simulator imports in uerp/); no "guaranteed/reserved/confirmed bed" wording |
| Protocol tests | `pytest tests/unit/test_exception_protocol.py` | **4/4 PASS** |
| Evidence API | `pytest tests/api/test_evidence_api.py` | **3/3 PASS** locally against MongoDB Atlas (`DB_NAME=saarthi`): expiry computed at read time with injected clock (also on console candidates); restriction after ack → CONFLICTING; revocation → REVOKED; RBAC |
| Full suites | pytest / Jest | Local `pytest tests -q`: **97/97 PASS** (34.35s against MongoDB Atlas `saarthi`). Local Jest (`npm test -- --watchAll=false`): **6 suites, 34/34 PASS** (including new `Step07Evidence.test.js`: InspectorCard 4 dimensions, uncovered arrival window, EXPIRED/CONFLICTING/REVOKED, no guarantee wording; RequestActions 2 min validity selector) |
| Live browser walk-through | Chrome DevTools (`http://localhost:3000`, 1280×900) | **PASS** — (1) `/hospital` (H-01 coordinator): validity defaulted to `60 min`, selected `2 min (short demo)`, clicked Acknowledge → recorded v2; (2) `/inspector/INC-0002?hospital=H-01` (dispatcher): `ACKNOWLEDGED · arrival window not covered`, `Used for decisions as: REPORTED`, 4 dimensions (`E-CAP-1`, `E-REC-7`, `E-TMP-6`, `E-INT-3`); (3) reloaded after real 2-min expiry → `EXPIRED` (`E-REC-4`/`E-TMP-2`, `Expired at 04:13 PM`, never shown as current, SI-3); (4) coordinator re-acknowledged (`60 min`, v3) + reported `TEST_ Cath lab maintenance` (`CATH_LAB`, v1) → Inspector showed `CONFLICTING` (`E-CAP-2`, `Used for decisions as: CONFLICTING`, Reception `E-REC-7`, Temporal `E-TMP-5`); (5) coordinator revoked (v5) → Inspector showed `REVOKED` (`E-REC-2`, outranking `CONFLICTING`, Temporal `E-TMP-1`). DemoBanner present; no horizontal overflow; 5 screenshots + video captured. |
| Clean-up | MongoDB Atlas `saarthi` check | Test requests, acknowledgements, restrictions, events, and processed_events for `INC-0002` deleted; DB restored to 12 hospitals, 8 incidents, 0 open requests/acks/restrictions (append-only `audit_events` preserved). |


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
| Invariant | Test (`backend/tests/safety/test_safety_invariants.py`) | Result |
|---|---|---|
| SI-1 | `test_si1_no_destination_change_without_authorised_human_decision` | **PASS** |
| SI-2 | `test_si2_departure_never_waits_on_hospital_ack_or_verification` | **PASS** |
| SI-3 | `test_si3_expired_revoked_conflicting_never_shown_as_current` | **PASS** |
| SI-4 | `test_si4_older_event_never_overwrites_newer_revocation_or_version` | **PASS** |
| SI-5 | `test_si5_hospital_silence_stored_as_no_response_never_accept_or_refuse` | **PASS** |
| SI-6 | `test_si6_unknown_patient_condition_valid_and_stays_unknown` | **PASS** |
| SI-7 | `test_si7_decision_engine_cannot_read_simulator_ground_truth` | **PASS** |
| SI-8 | `test_si8_selective_verification_never_suppresses_mandatory_pre_alert` | **PASS** |
| SI-9 | `test_si9_no_ui_or_engine_claims_guaranteed_admission_or_reserved_resources` | **PASS** |
| SI-10 | `test_si10_no_real_patient_data_credentials_or_secrets_in_repo` | **PASS** |
