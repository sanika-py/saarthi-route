# ARCHITECTURE.md — SAARTHI

Modular monolith. One FastAPI backend, one React SPA, one MongoDB database. The five UERP engines are logically independent pure modules inside the backend. No microservices, no paid AI, no extra infrastructure.

## 1. System architecture
```
┌──────────────────────── Browser (React SPA) ────────────────────────┐
│ Dispatcher Console │ Incident Detail │ Hospital Reception Portal      │
│ Ambulance Status (read-only) │ Evidence Inspector                     │
│ Simulation & Evaluation │ Outcome Reconciliation │ Audit              │
│ Permanent DEMONSTRATION MODE banner on every screen                   │
│ IndexedDB: offline cache (ambulance view, later phase)                │
└───────────────────────────────┬──────────────────────────────────────┘
               REST /api/*  +  WebSocket /ws (fallback: 3-second polling, same event shape)
                    (Kubernetes ingress: /api → backend :8001, else → frontend :3000)
┌───────────────────────────────▼──────────────────────────────────────┐
│ FastAPI modular monolith (backend/server.py entry)                    │
│  core/      config · security · rbac · db · events (idempotency,      │
│             version gate)                                             │
│  routes/    auth · incidents · hospitals · evidence · verification ·  │
│             acknowledgements · decisions · routing · outcomes ·       │
│             audit · simulation · ws                                   │
│  services/  orchestrate DB reads/writes, call uerp/, write audit      │
│  uerp/      PURE, deterministic, side-effect free                     │
│             evidence_engine · verification_engine · stability_engine │
│             exception_protocol · reconciliation · params              │
│  routing/   RoutingAdapter → osrm_adapter | stored_adapter (fallback) │
└───────┬───────────────────────────────────┬──────────────────────────┘
        │                                   │ ObservableEvent only
  MongoDB (app collections)          ┌──────▼──────────────────────────┐
  users · hospitals · incidents ·    │ simulation/ (separate package)  │
  evidence · acknowledgements ·      │ ground_truth (own collection    │
  verification_requests ·            │ sim_ground_truth) · observable_ │
  decisions · proposals ·            │ feed · failures · baselines ·   │
  restrictions · outcomes ·          │ runner · metrics                │
  audit_events · processed_events    │ uerp/ & services/ have no import│
                                     │ path or DB access to it (SI-7)  │
                                     └─────────────────────────────────┘
External: OpenStreetMap tiles (Leaflet, attribution required) · public OSRM routing (rate-limited, not live traffic)
```

## 2. Data flow
```
Simulator ground truth ──(delay / noise / loss)──► ObservableEvent feed ─┐
Hospital Portal action ──────────────────────────────────────────────────┤
Dispatcher phone-verification entry ─────────────────────────────────────┤
                                                                          ▼
                                POST /api/events  (idempotent event_id, per-(incident,hospital) version)
                                                                          │  duplicate → no-op; lower version → STALE, rejected (SI-4)
                                                                          ▼
                                Evidence Engine updates evidence state  (evidence only, NEVER destination)
                                                                          ▼
                                Verification Engine ranks questions R0–R6 (mandatory pre-alert always, SI-8)
                                                                          ▼
                                Stability Engine: material change? eligible?
                                                                          ▼
                                Dispatcher / medical control sees proposal + consequences
                                                                          │ explicit human authorisation (SI-1)
                                                                          ▼
                                POST /api/decisions ──► destination record
                                                                          ▼
                                Audit event on every step; outcome record at handover
```
Ambulance departure runs in parallel and never waits on any step above (SI-2).

## 3. UERP decision flow (per incident, on every evidence event or route change)
```
Permissible candidates P (from authorised capability requirements; UNKNOWN → broad set)
  P empty ───────────────────────────────────────► ABSTAIN + escalate to medical control   (R0)
Recompute evidence status for current destination D and each alternate
Mandatory pre-alert to D — always, outside selection                                       (R1, SI-8)
D evidence REVOKED / CONFLICTING / EXPIRED? ── yes ─► ESCALATE, material change = true     (R2)
D UNKNOWN / REPORTED and response latency fits? ─ yes ─► VERIFY_FIRST on D (non-blocking)  (R3)
Alternate within ETA threshold, capability advantage, weak evidence? ─ yes ─► OPTIONAL_FOLLOW_UP (R4)
Otherwise ─────────────────────────────────────► NO_ROUTINE_VERIFICATION                   (R5)
Reassessment window too short to act on an answer ─► ABSTAIN from verification, preserve D (R6)
Material change + eligible ─► REASSESSMENT_PROPOSED (needs human decision, never automatic)
```

## 4. Hospital evidence state machine
```
UNKNOWN ──report──► REPORTED ──incident ack──► ACKNOWLEDGED ──validity elapsed──► EXPIRED
   │                    │                           │  └──hospital withdraws──► REVOKED ──(new ack, version > v)──► ACKNOWLEDGED
   │                    └──contradiction──► CONFLICTING ◄──restriction contradicts capability──┘
   └── connectivity lost (any state) ──► CACHED (last known, age shown; tracked separately)
incident completed ──► CLOSED (audit preserved)
Display precedence: REVOKED > CONFLICTING > EXPIRED > ACKNOWLEDGED > REPORTED > CACHED > UNKNOWN
```

## 5. Module boundaries
| Module | May import | Must not import |
|---|---|---|
| uerp/* | uerp/params, models | db, services, routes, simulation |
| services/* | core, models, uerp, routing | simulation/ground_truth |
| routes/* | core, services, models | uerp directly for writes, simulation/ground_truth |
| simulation/ground_truth | — | (imported only by observable_feed and runner) |
| simulation/baselines | uerp (same observable snapshot) | ground_truth |

## 6. Security
- All mutation endpoints enforce server-side role checks, Pydantic validation and version checks; the frontend is never the sole enforcement point.
- Hospital coordinators are scoped to their own hospital_id inside every query.
- Secrets only via platform environment; templates hold names only (SI-10).
- Auth method pending confirmation (brain.md D-06).
