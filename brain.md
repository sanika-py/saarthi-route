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
Current (actual, after Step 01):
```
/app
├── brain.md  TASKS.md  DESIGN.md  ARCHITECTURE.md  API_CONTRACTS.md  TEST_REPORT.md  README.md  .gitignore
├── backend/   server.py  requirements.txt  pytest.ini  .env (platform-managed)  .env.example
├── frontend/  package.json  craco.config.js  tailwind.config.js  .env (platform-managed)  .env.example
│   └── src/   App.js (smoke page)  index.js  App.css  index.css  components/ui/ (shadcn, scaffold)
├── memory/    test_credentials.md
└── tests/     (scaffold, empty)
```
Planned (created in the step that first uses each file; no placeholder files):
```
backend/core/ models/ routes/ services/ uerp/ routing/ simulation/ seed/ tests/{unit,api,integration,safety,simulation}
frontend/src/styles/ components/ pages/ api/ tests/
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
Collections: users, hospitals, incidents, evidence, acknowledgements, verification_requests, decisions, proposals, restrictions, outcomes, audit_events (append-only), processed_events (unique event_id), sim_ground_truth (simulator-only). Field lists: Build Book 9.1, mirrored in API_CONTRACTS.md. Not yet created (Step 03).

## 9. API contracts
See API_CONTRACTS.md. Implemented so far: `GET /api/health` only.

## 10. Environment variable names only
Backend: MONGO_URL, DB_NAME, JWT_SECRET, ROUTING_MODE, OSRM_URL, DEMO_MODE, CORS_ORIGINS (scaffold).
Frontend: REACT_APP_BACKEND_URL (scaffold, required), REACT_APP_DEMO_MODE.
Templates: `backend/.env.example`, `frontend/.env.example` (names only).

## 11. Real vs simulated vs future
| Item | Status |
|---|---|
| OpenStreetMap tiles, OSRM public routing | Real (rate-limited public service; stored-route fallback) |
| Hospital names/locations | Partly real (public areas) or SYNTHETIC, labelled per record |
| Hospital readiness, capabilities availability, acks, restrictions | Simulated |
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
- D-06 OPEN — authentication method. The approved plan-mode plan specifies Emergent-managed sign-in (email + password and Google) with admin-assigned roles; Build Book A8 and the JWT_SECRET variable describe seeded demo accounts with self-issued JWT. To be confirmed by the user before Step 04. JWT_SECRET is kept in the template as instructed.
- D-08 Step 02 extra file justifications: `components/navItems.js` (single nav list shared by SideRail and BottomNav), `pages/ScreenPending.jsx` (one empty-state page reused for all not-yet-built routes, avoids six placeholder files), `pages/Login.jsx`, `src/setupTests.js` (Jest polyfills for React Router 7), `package.json` `jest.moduleNameMapper` (Jest 27 cannot resolve `react-router/dom` package export). No dependency added other than @fontsource/lexend. Unit tests use React's own `act` + `react-dom/client` instead of adding @testing-library.
- D-09 `/` redirects to `/console`; the Step 01 health smoke page was removed (endpoint `/api/health` kept). `/design` stays in the rail marked "dev"; remove or gate before production (Step 12).
- D-10 Ambulance and Inspector nav links point to `/ambulance/unassigned` and `/inspector/unselected` until real IDs exist (Steps 06–07).
- D-11 Removed the scaffold's Google Fonts (Inter) link from `public/index.html` — no runtime font CDN.
- D-12 Banner is part of the fixed page frame (never scrolls away); content scrolls inside `#main-content`. — original design.md received (upload "design (1).md") and inserted verbatim as DESIGN.md Part 1 between BEGIN/END markers; byte-identical to the upload (SHA-256 860fd186…d6e1). All Addendum 10.1 hex values match the original. Original gives radius-card 18–22px and radius-large 26–30px as suggestions; the Addendum fixes them at 20px and 28px (within range).

## 13. Task statuses (mirror of TASKS.md)
| Step | Task | Status |
|---|---|---|
| 01 | Project setup, documentation, architecture | VERIFIED (approved by user) |
| 02 | Design system and application shell | IN PROGRESS (all acceptance checks passed; awaiting user approval) |
| 03–12 | — | NOT STARTED |

## 14. Files created and modified
Step 01 created: brain.md, TASKS.md, DESIGN.md, ARCHITECTURE.md, API_CONTRACTS.md, TEST_REPORT.md, backend/.env.example, frontend/.env.example.
Step 02 created: frontend/src/styles/tokens.css, styles/base.css, components/{DemoBanner,AppShell,SideRail,BottomNav,PrimaryButton,SectionHeader,MetricCard,StateViews,EvidenceBadge}.jsx, components/navItems.js, pages/{DesignGallery,ScreenPending,Login}.jsx, src/setupTests.js, src/tests/{EvidenceBadge,contrast,AppShell}.test.js.
Step 02 modified: frontend/src/App.js (router), src/index.js (font + token imports), src/index.css (removed scaffold body font), tailwind.config.js (sa-* tokens), public/index.html (title, removed Inter CDN), package.json (@fontsource/lexend, jest moduleNameMapper).
Step 01 follow-up modified: DESIGN.md (Part 1 filled with original design.md verbatim).
Step 01 modified: README.md (rewritten), .gitignore (env template rules), backend/server.py (added GET /api/health), frontend/src/App.js (replaced scaffold splash with health smoke page).

## 15. Actual test results
See TEST_REPORT.md. Step 01: `GET /api/health` → HTTP 200 `{"status":"OK","database":"OK",...}` on localhost:8001 and on the external preview URL; preview page `/` rendered the response (Playwright screenshot).
Step 02: Jest 25/25 passed (EvidenceBadge 11, contrast 1, AppShell 13). Testing agent iteration_1: frontend 100% (banner on 9 routes, rail/bottom-nav breakpoints, no horizontal scroll at 375/320, Tab order + focus ring, Lexend computed, zero console errors).

## 16. Verified screens
- `/` smoke page (Step 01) — removed in Step 02.
- `/design` at 1920×800 and 375×800 (normal and greyscale); `/hospital` at 375; `/ambulance/unassigned` at 1920. All show banner; no horizontal scroll.

## 17. Known bugs
No functional bugs. Open observations:
- In greyscale, EXPIRED (peach) and REPORTED (sky) have similar light fills with no border; they remain distinguishable by text and glyph (clock vs i) but not by fill alone. Option: add a border to one of them (needs user decision; Addendum 10.3 specifies no border).
- Phone layout has no SAARTHI wordmark (brand is in the desktop rail only). Demo banner wraps to 3 lines at 375/320px.
- `/design` is reachable on phones only by URL (by design).

## 18. Deployment status
Preview running at the platform preview URL (in `frontend/.env` REACT_APP_BACKEND_URL). Not deployed to production. Production deploy is a user-initiated action on Emergent and consumes credits; not attempted in Step 01.

## 19. Exact next action
Wait for user approval of Step 02. Resolve D-06 (auth method) before Step 04. Next: Step 03 — Database, schemas, synthetic datasets.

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
