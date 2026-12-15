# SAARTHI — Emergency Intelligence & Coordination System (MVP Plan)

A dispatcher-led coordination layer over existing emergency services that judges how trustworthy each hospital's reception information is, and asks hospitals only the questions that could change a destination decision.
It supports human decisions and never reroutes, diagnoses or replaces clinical judgement, dispatch or hospital systems. It follows the SAARTHI Build Book as the source of truth.

## Who it's for
- **Dispatcher** — main operator: creates incidents, reviews hospitals and evidence, runs selective verification, sets the authorised destination.
- **Hospital coordinator** — sees only requests for their own hospital; acknowledges, states limitations, revokes, reports restrictions.
- **Administrator** — assigns roles and hospitals to people, sees the audit history.
- Later phases: medical control, ambulance crew, researcher.

## Core features and experience (Phase 1)
- **Sign-in with roles** — real accounts (email + password or Google). New people have no access until an administrator gives them a role (and a hospital, for coordinators). Every action is checked on the server, not just hidden in the screen.
- **Permanent demonstration banner** — "DEMONSTRATION MODE — synthetic data. Not clinically validated. Not for operational emergency use." Cannot be dismissed.
- **Dispatcher console** — active-incident counts (active, awaiting verification, acknowledged, evidence exceptions), incident list, Mumbai map with candidate hospitals, route/ETA card, evidence labels per hospital, current authorised destination card, verification queue, operational alerts. Updates live when hospitals respond.
- **Incident creation and detail** — temporary incident ID, location on the map, observations that may stay UNKNOWN (no diagnosis), authorised capability requirements, evidence timeline, verification requests, decision history.
- **Hospital registry** — about 10–12 synthetic Mumbai hospitals with documented capabilities, each marked PUBLIC or SYNTHETIC location, including 2–3 that do not take part in the portal.
- **Clinical policy filter** — only hospitals meeting the authorised capability requirements become candidates; if none qualify, the system abstains and escalates.
- **Routes and ETA** — real road routes via the public OSRM service, shown as ranges and labelled "road-network estimate, not live traffic"; automatically falls back to stored routes if OSRM is slow or down.
- **Evidence engine** — each hospital's evidence follows the lifecycle UNKNOWN, REPORTED, ACKNOWLEDGED, EXPIRED, CONFLICTING, REVOKED, CACHED, CLOSED, with the Build Book's precedence (Revoked > Conflicting > Expired > Acknowledged > Reported > Cached > Unknown). Expiry is worked out on the server. Duplicate events are ignored and out-of-order events are rejected.
- **Evidence inspector** — for each hospital: source, timestamp, scope, arrival-window coverage, conflicts, expiry, revocation, a plain-language explanation and the rule ID that produced the label.
- **Selective verification queue** — rules R0–R6 from the Build Book (first match wins): ABSTAIN, MANDATORY pre-alert, ESCALATE, VERIFY_FIRST, OPTIONAL_FOLLOW_UP, NO_ROUTINE_VERIFICATION, each with its reason. Verification never holds up ambulance departure. Mandatory pre-alerts are always sent and can't be filtered out. Shows the communication workload (non-mandatory requests).
- **Telephone verification entry** — dispatcher records a hospital's phone answer in a structured form; it becomes evidence marked as coming from the phone.
- **Hospital reception portal (mobile-first)** — incoming requests with only the necessary incident info and arrival window; actions: Acknowledge, Acknowledge with limitation, Unable to confirm, Revoke; a separate screen for reporting operational restrictions. Wording is always "Reception acknowledged by hospital", never "bed reserved". Silence is recorded as NO_RESPONSE, never as yes or no.
- **Authorised destination** — only a dispatcher can set or change the destination, and every change is saved with who, when and why. No automatic rerouting.
- **Deterministic failure scenarios** — dispatcher can trigger synthetic events (traffic disruption on a route, hospital restriction, report contradicting capabilities, acknowledgement expiry, hospital silence) to show evidence turning Conflicting or Expired.
- **Audit log** — versioned history of every evidence event, request, response and destination decision.
- **Editable demo parameters** — e.g. material ETA change, default acknowledgement validity, expected response latency, all labelled as demonstration assumptions.

## User flow
1. Dispatcher signs in, opens the console, creates an incident (location, observations, temporary ID). The ambulance is shown as already moving.
2. The system filters permitted hospitals, fetches routes/ETAs and labels each hospital's evidence.
3. The verification queue shows only the hospitals worth asking, with reasons; dispatcher sends requests or records phone answers.
4. The hospital coordinator sees the request in the portal and acknowledges, adds limitations, says unable to confirm, or revokes later.
5. The dispatcher's console updates live; the evidence inspector explains every label.
6. The dispatcher sets or changes the authorised destination; all steps are in the audit log.

## UI/UX feel
Exactly as the Build Book's DESIGN.md: Lexend font, white cards on white, ink-black text and primary buttons, pastel colours used only for meaning (peach = expired/warning, sky = reported, lavender = current destination, mint = route/ETA only, never on a hospital). Critical states use black labels with white text, not red. Every evidence label has text and an icon, not just colour. Dispatcher screens use a left rail; hospital portal is mobile-first with bottom navigation. No gradients, glass effects or heavy shadows. Initials avatars instead of photos.

## Implementation phases
**Phase 1 — MVP (built now):** everything listed under Core features above.

**Phase 2 — Decision stability and the transport side:** Decision Stability Engine (Preserve, Eligible for reassessment, Reassessment proposed, Escalated, Abstained) with consequence-aware proposals; medical-control approval or rejection; read-only ambulance view with approved destination, ETA and connectivity badge plus offline cache; outcome reconciliation (arrival, handover, mismatch, further transfer).

**Phase 3 — Research and evaluation:** independent simulator with hidden ground truth and failure injection (incorrect reports, delays, missing updates, network failure, traffic), baselines B1–B5 versus UERP 2.0, configuration panel (participation, error rates, latency, incident count, seed), results dashboard and export. Shows only measured numbers from actual runs.

## Assumptions
- "No demo" means no ready-made demo accounts and no landing page: the app opens straight to sign-in. The demonstration-mode banner stays because the Build Book requires it.
- Sign-in is Emergent-managed (email + password and Google), which covers the requested token-based, role-based access; no keys needed.
- The first administrator email will be requested at the start of the build; everyone else starts with no access until assigned a role.
- Hospital coordinators are tied to one hospital and see only that hospital's requests.
- Hospital names, capabilities and readiness are synthetic; locations are real Mumbai areas; no partnership claims.
- Incidents and observations are synthetic; no real patient data.
- The app is built in JavaScript React on the existing project setup rather than TypeScript; behaviour and screens are unaffected.
- Routes use the free public OSRM service; heavy use may be rate-limited, in which case stored routes are used and labelled.
- No AI models or paid services; all decisions come from inspectable, fixed rules.
- Screens are delivered in English.
