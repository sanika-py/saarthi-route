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

Automated test suites (pytest, browser E2E): not yet created; first created in Step 02/04.

## Simulated functionality
No simulated components exist yet (synthetic data arrives in Step 03, simulator in Step 10).

## Future / deferred functionality
Not tested — not implemented: live hospital integrations, real telephony, live traffic, clinical validation, large-scale evaluation, DPDP assessment.

## Safety invariant suite (Step 11)
| Invariant | Test | Result |
|---|---|---|
| SI-1 … SI-10 | Not yet written | — |
