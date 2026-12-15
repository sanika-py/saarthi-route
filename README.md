# SAARTHI — Emergency Intelligence & Coordination System
*Every second. A better decision.*

> **DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use.**

SAARTHI is a dispatcher-led decision-support layer for Mumbai ambulance destination reliability (Singularity 2.0, PS-01). It evaluates how trustworthy each hospital's reception evidence is and asks hospitals only the questions that could change a destination decision (UERP 2.0). It never diagnoses, never reroutes automatically, never makes an ambulance wait for a hospital reply, and never claims a bed or admission is guaranteed.

## Current state
Step 01 of 12 (setup, documentation, smoke test). No application features yet. See `TASKS.md` for status and `brain.md` for the full source of truth.

## Stack
React (JavaScript, CRA + craco, Tailwind) · FastAPI + Pydantic · MongoDB · Leaflet + OpenStreetMap · OSRM (public, with stored-route fallback) · deterministic Python rules (no AI models).

## Documents
| File | Purpose |
|---|---|
| brain.md | Permanent source of truth: requirements, UERP 2.0, safety invariants, decisions, status, next action |
| TASKS.md | 12-step task board |
| DESIGN.md | Visual specification (original design.md + SAARTHI Addendum) |
| ARCHITECTURE.md | Architecture, data-flow, decision-flow and evidence state diagrams |
| API_CONTRACTS.md | Endpoint table, event envelope, collections |
| TEST_REPORT.md | Actual test results only |

## Running (Emergent preview)
Services are supervisor-managed: backend on 0.0.0.0:8001, frontend on 3000; ingress sends `/api/*` to the backend.
- Restart after env or dependency changes: `sudo supervisorctl restart backend` / `frontend`
- Health check: `curl $REACT_APP_BACKEND_URL/api/health`
- Environment variable names: `backend/.env.example`, `frontend/.env.example`. Values are set by the platform; never commit secrets.

## Real vs simulated
Real: OpenStreetMap tiles, OSRM road-network routing (not live traffic). Simulated: hospital readiness, acknowledgements, restrictions, patient observations, traffic and monsoon disruptions, handovers. Hospital names/locations are labelled PUBLIC or SYNTHETIC per record. No hospital is a partner.

## Deployment
Not deployed. Production deploy is a user-initiated Emergent action.
