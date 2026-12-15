# PRD — SAARTHI
Original problem statement: SAARTHI — Complete System Architecture & Technical Blueprint (Emergency Intelligence & Coordination System, UERP 2.0), plus the "SAARTHI — Build Book for Emergent" PDF. Full text and requirements are kept in /app/brain.md (permanent source of truth).

## Architecture
Modular monolith: React (JS) + FastAPI + MongoDB; pure deterministic UERP engines; separate simulator package. See /app/ARCHITECTURE.md.

## User personas
Dispatcher (primary), Hospital coordinator, Administrator; later Medical control, Ambulance crew, Researcher.

## Core requirements (static)
Safety invariants SI-1..SI-10 (brain.md §4); evidence state machine; selective verification R0–R6; human-authorised destination only; demo banner everywhere.

## Implemented
- 2026-12-15 — Step 01: docs (brain, TASKS, DESIGN, ARCHITECTURE, API_CONTRACTS, TEST_REPORT, README), .env.example templates, GET /api/health, smoke page at `/`. DESIGN.md Part 1 = uploaded design.md verbatim. Step 01 approved.
- 2026-12-15 — Step 02: design tokens, Lexend, app shell (demo banner, side rail, bottom nav), PrimaryButton, SectionHeader, MetricCard, StateViews, EvidenceBadge (7 states), /design gallery, empty-state routes. Jest 25/25, testing agent 100%.
- 2026-12-15 — Step 03: Pydantic models for 12 collections, core/db.py indexes + append-only audit, idempotent seed (12 synthetic hospitals at OSM-verified Mumbai localities, 3 non-participating; 8 synthetic incidents), ground-truth isolation and no-national-ID tests (pytest 23/23). Sign-in decided: Emergent-managed Google, first admin sanikachougule18@gmail.com. REPORTED badge border.
- 2026-12-15 — Step 04: Emergent-managed Google sign-in (Clerk), roles in DB (PENDING default, ADMIN via ADMIN_EMAIL), RBAC on all routes, incidents/hospitals/hospital-requests/evidence stub/audit/users APIs, idempotent version-gated POST /api/events, WebSocket /api/ws, decisions 501 stub, Users and roles admin page. pytest 47/47, live Clerk 19/19, frontend 100%.
- 2026-12-15 — Step 05: dispatcher console (incident cards, OSM map, lavender destination card, mint stored-ETA card, candidate cards with policy filter and ABSTAIN R0, verification-queue placeholder, alerts, counters, live WebSocket refresh), incident detail (Unknown/Suspected/Assessed labels, observation and capability editors with audit, timeline), keyboard-operable create form. pytest 51/51, Jest 27/27, testing agent iteration_3 passed with 4 findings fixed. Approved.
- 2026-12-15 — Step 06: mobile-first hospital reception portal (/hospital: own-hospital requests, arrival window, statuses only, Acknowledge / with limitations / Unable to confirm / Report exception / Revoke, disclaimer copy), ack_service (server-set versions and timestamps, stale rejection, idempotent event_id, supersede/revoke), phone verifications, versioned restrictions with affected-incident notices, NO_RESPONSE job, manual dispatcher reception request, read-only /ambulance/:id with Online/Reconnecting/Offline + CACHED, role-scoped navigation. pytest 63/63, Jest 31/31, testing agent iteration_4 passed; findings fixed. Approved.
- 2026-12-15 — Step 07 (in progress, wrapped at user request): pure Evidence-Aware Reception Engine (four dimensions, precedence, rule ids, explanations, injected clock), Reception Exception Protocol module, GET /api/incidents/{id}/evidence wired, console candidates and ambulance view use real engine output, /inspector/:incidentId page. pytest 97/97, Jest 31/31; browser walk-through + testing agent pending.

## Prioritized backlog
- P0: Steps 07–08 evidence engine and selective verification (incl. "Record phone verification" UI).
- P1: Step 09 stability + routing (human-authorised decisions, OSRM); Step 10 outcomes + simulation; lifting/expiring service restrictions.
- P2: Step 11 adversarial tests; Step 12 deployment.

## Next tasks
Finish Step 07 verification (browser walk-through, testing agent), then user approval; then Step 08 — Selective Verification Engine.
