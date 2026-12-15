# TASKS.md
Statuses: NOT STARTED | IN PROGRESS | BLOCKED | VERIFIED | DEFERRED
A task is VERIFIED only after every acceptance criterion has passed with recorded evidence and user approval.
Steps may not be reordered. If a step is BLOCKED, work stops and is reported; it is not skipped.

| Step | Task | Depends on | Status | Evidence | Blockers |
|---|---|---|---|---|---|
| 01 | Project setup, documentation, architecture | none | VERIFIED | /api/health 200 OK (local + preview); `/` screenshot shows response; all docs created; .env.example names only (TEST_REPORT.md) ; DESIGN.md Part 1 byte-identical to uploaded design.md (SHA-256 match) | Approved by user. Auth method (D-06) carried to Step 04 |
| 02 | Design system and application shell | 01 | IN PROGRESS | Jest 25/25; testing agent iteration_1 frontend 100%; screenshots of /design at 1920 and 375 (+greyscale); contrast ratios in TEST_REPORT.md | Awaiting user approval |
| 03 | Database, schemas, synthetic datasets | 01 | NOT STARTED | | |
| 04 | Backend foundation and API contracts | 03 | NOT STARTED | | Needs auth decision D-06 |
| 05 | Dispatcher console and incident management | 02, 04 | NOT STARTED | | |
| 06 | Hospital portal and ambulance status | 02, 04 | NOT STARTED | | |
| 07 | Evidence-Aware Reception Engine | 04, 06 | NOT STARTED | | |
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
