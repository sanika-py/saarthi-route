# TASKS.md
Statuses: NOT STARTED | IN PROGRESS | BLOCKED | VERIFIED | DEFERRED
A task is VERIFIED only after every acceptance criterion has passed with recorded evidence and user approval.
Steps may not be reordered. If a step is BLOCKED, work stops and is reported; it is not skipped.

| Step | Task | Depends on | Status | Evidence | Blockers |
|---|---|---|---|---|---|
| 01 | Project setup, documentation, architecture | none | VERIFIED | /api/health 200 OK (local + preview); `/` screenshot shows response; all docs created; .env.example names only (TEST_REPORT.md) ; DESIGN.md Part 1 byte-identical to uploaded design.md (SHA-256 match) | Approved by user. Auth method (D-06) carried to Step 04 |
| 02 | Design system and application shell | 01 | VERIFIED | Jest 25/25; testing agent iteration_1 frontend 100%; screenshots of /design at 1920 and 375 (+greyscale); contrast ratios in TEST_REPORT.md | Approved by user |
| 03 | Database, schemas, synthetic datasets | 01 | VERIFIED | pytest unit 23/23; seed twice: 12 hospitals + 8 incidents inserted then 0 inserted, counts unchanged; non-participating H-05/H-07/H-11; 13 collections + unique indexes listed (TEST_REPORT.md) | Approved by user |
| 04 | Backend foundation and API contracts | 03 | VERIFIED | pytest 47/47; live Clerk suite 19/19; frontend sign-in UI 100% (iteration_2); curl transcript; OpenAPI route list; WebSocket verified through ingress (TEST_REPORT.md) | Approved by user |
| 05 | Dispatcher console and incident management | 02, 04 | VERIFIED | pytest 51/51; Jest 27/27; testing agent iteration_3 (live 7/7, UI flows incl. keyboard-only create, live refresh); screenshots of /console and /incidents/INC-0001 at 1920 and 768 (TEST_REPORT.md) | Approved by user |
| 06 | Hospital portal and ambulance status | 02, 04 | VERIFIED | pytest 63/63; Jest 31/31; live suite incl. test_live_reception.py 7/7; testing agent iteration_4 (all requested flows, NO_RESPONSE live after 3 min, console updates live on revocation); screenshots of /hospital, /console after revocation, /ambulance/AMB-31 online and offline at 375 (TEST_REPORT.md) | Approved by user |
| 07 | Evidence-Aware Reception Engine | 04, 06 | IN PROGRESS | pytest 97/97 (engine table 27, protocol 4, evidence API 3); Jest 31/31; Inspector screenshot /inspector/INC-0002 at 1920 and 375. Testing agent and browser state walk-through NOT yet run (paused by user) | Wrap-up requested by user; browser verification of expire/revoke/conflict pending |
| 08 | Selective Verification Engine | 07 | NOT STARTED | | |
| 09 | Decision Stability and routing | 08 | NOT STARTED | | |
| 10 | Outcome reconciliation and simulation | 09 | NOT STARTED | | |
| 11 | Integration, adversarial testing, bug fixes | 10 | NOT STARTED | | |
| 12 | Deployment and final verification | 11 | NOT STARTED | | |

## Deferred items
- Live hospital integrations, real telephony, live traffic feeds
- Clinical validation of thresholds and destination policy
- Large-scale Monte Carlo evaluation
- DPDP (Digital Personal Data Protection) assessment
