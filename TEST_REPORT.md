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
No simulated components exist yet (synthetic data arrives in Step 03, simulator in Step 10).

## Future / deferred functionality
Not tested — not implemented: live hospital integrations, real telephony, live traffic, clinical validation, large-scale evaluation, DPDP assessment.

## Safety invariant suite (Step 11)
| Invariant | Test | Result |
|---|---|---|
| SI-1 … SI-10 | Not yet written | — |
