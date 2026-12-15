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

## Prioritized backlog
- P0: Step 02 design system/shell; Step 03 data; Step 04 backend + auth; Steps 05–08 console, portal, evidence, verification.
- P1: Step 09 stability + routing; Step 10 outcomes + simulation.
- P2: Step 11 adversarial tests; Step 12 deployment.

## Next tasks
Await user approval of Step 01; resolve auth method (D-06) and original design.md (D-07).
