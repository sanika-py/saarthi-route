# SAARTHI — Emergency Intelligence & Coordination System
*Every second. A better decision.*

> **DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use.**

SAARTHI is a dispatcher-led, uncertainty-aware emergency destination coordination system for Mumbai (Singularity 2.0, PS-01). It answers one question: **how reliable is the evidence behind this ambulance destination, and what is the least communication needed to make it more reliable?**

Its core protocol is **UERP 2.0 (Uncertainty-Aware Emergency Reception Protocol)**, implemented as five pure, deterministic Python engines:
1. **Evidence-Aware Reception Engine** (`backend/uerp/evidence_engine.py`)
2. **Reception Exception Protocol** (`backend/uerp/exception_protocol.py`)
3. **Selective Verification Engine** (`backend/uerp/verification_engine.py`, rules R0–R6)
4. **Decision Stability Engine** (`backend/uerp/stability_engine.py`)
5. **Outcome Reconciliation Engine** (`backend/uerp/reconciliation.py`)

SAARTHI never diagnoses, never reroutes automatically (SI-1), never waits for a hospital reply before departure (SI-2), never displays expired/revoked/conflicting evidence as current (SI-3), never lets an older event overwrite a newer revocation (SI-4), never treats hospital silence as acceptance or refusal (SI-5), never requires Aadhaar/ABHA, and never claims guaranteed admission or reserved physical resources (SI-9).

---

## Stack
- **Frontend:** React 19 (JavaScript, CRA + CRACO), Tailwind CSS, React Router 7, TanStack Query, Leaflet + React-Leaflet (OpenStreetMap tiles), self-hosted Lexend (`@fontsource/lexend`).
- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, deterministic UERP 2.0 Python modules (no LLM, no diagnostic AI).
- **Database:** MongoDB (Motor / PyMongo async driver).
- **Auth & Realtime:** Clerk (`@clerk/react` + Clerk Backend API/JWKS, DB-backed RBAC) enabled by default in production; optional `DEMO_MODE=true` / `REACT_APP_DEMO_MODE=true` enables a login-free synthetic demo with role switching (`Dispatcher`, `Hospital H-01`, `Ambulance AMB-02`, `Medical Control`). WebSockets `/api/ws` with 3-second polling fallback.
- **Live Demo URL:** `https://saarthi-route.vercel.app` (Vercel Services deployment with `DEMO_MODE=true`).
- **Routing:** `RoutingAdapter` supporting OSRM with automatic fallback to `StoredAdapter` (precomputed polyline + simulated disruption multiplier).

---

## Documentation
| File | Purpose |
|---|---|
| `brain.md` | Permanent source of truth (requirements, UERP 2.0, SI-1..SI-10, decisions, status) |
| `TASKS.md` | 12-step task board with recorded evidence and deferred items |
| `DESIGN.md` | Visual specification (original `design.md` + SAARTHI Addendum) |
| `ARCHITECTURE.md` | Architecture, data-flow, decision-flow, and evidence state diagrams |
| `API_CONTRACTS.md` | Complete REST + WebSocket endpoint table and collections |
| `TEST_REPORT.md` | Actual test outputs across unit, API, simulation, safety, E2E, and frontend suites |

---

## Running locally

### 1. Environment variables (never commit real secrets)
Copy the variable names from `backend/.env.example` and `frontend/.env.example` into gitignored `.env` files:
- `backend/.env`: `MONGO_URL`, `DB_NAME` (e.g., `saarthi`), `CORS_ORIGINS`, `ROUTING_MODE` (`STORED` or `OSRM`), `OSRM_URL`, `DEMO_MODE=true`, `ADMIN_EMAIL`, `CLERK_PUBLISHABLE_KEY`, `CLERK_SECRET_KEY`.
- `frontend/.env`: `REACT_APP_BACKEND_URL=http://127.0.0.1:8001`, `REACT_APP_DEMO_MODE=true`.

### 2. Backend setup & idempotent seed
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate   |   macOS/Linux: source .venv/bin/activate
pip install fastapi uvicorn python-dotenv pymongo motor pydantic email-validator pyjwt cryptography requests tzdata pytest pytest-xdist httpx websockets
python -m seed.seed
uvicorn server:app --host 127.0.0.1 --port 8001
```

### 3. Frontend setup & dev / production build
```bash
cd frontend
npx yarn@1.22.22 install
# Development server (port 3000):
npm start
# Production build (outputs frontend/build/):
npm run build
```

### 4. Running tests
```bash
# Backend (148 tests: unit, API, simulation, safety SI-1..SI-10 + concurrency, E2E integration)
cd backend && pytest tests -q

# Frontend (9 suites, 39 tests)
cd frontend && CI=true npm test -- --watchAll=false
```

---

## Deployment & Recovery

### Deployment status
- **Production build:** Verified (`frontend/build/` compiled cleanly via `craco build`).
- **Cloud production URL:** **Not deployed.** Production cloud deployment (Emergent Deploy, Vercel + Render/Railway, etc.) is user-initiated and may require hosting credits or paid plans. Local preview (`http://127.0.0.1:8001` + `http://localhost:3000` / static `frontend/build/`) is the verified fallback.
- To deploy to a cloud host: configure the environment variable names from `backend/.env.example` and `frontend/.env.example` in your platform's secret manager (never commit `.env`), run `python -m seed.seed` once against the production MongoDB database, deploy FastAPI (`uvicorn server:app --host 0.0.0.0 --port $PORT`) and the static `frontend/build/` bundle, and verify `/api/health`.

### Failure recovery
- **OSRM unavailable / rate-limited:** `ROUTING_MODE=OSRM` automatically falls back to `StoredAdapter` with a visible `"Route source: stored estimate (OSRM fallback)"` label. Set `ROUTING_MODE=STORED` to stay offline.
- **OSM map tiles fail:** `MapView` switches to a coordinate-list fallback with an `ErrorState` banner after 6 tile errors without blocking the page.
- **WebSocket disconnected:** `useLiveUpdates` automatically falls back to 3-second polling with identical payloads.
- **Database re-seeding:** `python -m seed.seed` uses `$setOnInsert` by business key and is safe to re-run without creating duplicates.
- **MongoDB Atlas M0 DB name limit:** Keep `DB_NAME` short (e.g., `saarthi`, ≤ 12 chars) so pytest worker databases (`<DB_NAME>_gw1_pytest_unit_test_seed`) stay within Atlas's 38-byte limit.

---

## Real vs Simulated vs Future
| Category | Items |
|---|---|
| **Implemented (real code)** | Clerk auth & DB-backed RBAC, incident CRUD, hospital registry, Evidence-Aware Reception Engine, Reception Exception Protocol, Selective Verification Engine (R0–R6), Decision Stability Engine, human-authorised decisions & mandatory pre-alerts, RoutingAdapter (OSRM + stored fallback), Outcome Reconciliation, append-only audit log, WebSockets + polling fallback, independent simulator, baselines B1–B5, Evaluation Dashboard |
| **Simulated (synthetic data)** | Hospital names ("Synthetic Hospital A–L"), declared capabilities, participation flags (H-05/H-07/H-11 non-participating), readiness/acknowledgements/restrictions, patient observations, traffic/monsoon disruptions, handover outcomes |
| **Future / Deferred** | Live hospital integrations, real telephony, live traffic feeds, clinical validation of thresholds, large-scale Monte Carlo evaluation, DPDP assessment |

---

## Final Statement of Limitations
- **Synthetic data only:** All hospital capabilities, reception acknowledgements, restrictions, patient observations, traffic disruptions, and outcomes are synthetic.
- **No hospital partnership:** No real hospital is connected to or partnered with this demonstration.
- **Not clinically validated:** All UERP 2.0 parameters (`backend/uerp/params.py`) are synthetic demonstration assumptions requiring clinical approval.
- **Not DPDP-certified:** No Digital Personal Data Protection (DPDP) compliance assessment has been performed.
- **Not authorised for live emergency use:** This software is a research and hackathon demonstration only.
