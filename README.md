# Saarthi
### Intelligent Ambulance Routing and Real-Time Hospital Readiness Verification

Saarthi is an emergency healthcare coordination platform that helps ambulance crews, dispatchers and hospitals coordinate patient transportation through case-specific hospital readiness verification, intelligent routing and uncertainty-aware decision-making.

## Live Demonstration

**[Launch Saarthi →](https://saarthi-route.vercel.app)**

[How to Demo](#how-to-demo) · [System Architecture](#3-system-architecture) · [Technology Stack](#4-technology-stack) · [Decision Engine](#5-uerp-20-decision-engine)

> **Current Demo Scope:** The prototype demonstrates emergency incident management, ambulance dispatch, hospital readiness verification, destination recommendations and fallback coordination using simulated emergency scenarios. Live hospital infrastructure and government emergency service integrations are outside the current demonstration scope.

### How to Demo

1. Open the [Live Demonstration](https://saarthi-route.vercel.app).
2. Navigate to the **Dispatcher Dashboard**.
3. Create or select a simulated emergency incident.
4. Review the patient's reported requirements and ambulance location.
5. Explore shortlisted hospitals based on capabilities and estimated travel time.
6. Initiate hospital readiness verification.
7. Open the **Hospital Portal** and simulate a confirmation or rejection.
8. Review how the UERP 2.0 decision engine evaluates hospital responses.
9. Approve the recommended destination and explore the ambulance route.
10. Test alternative scenarios, including hospital rejection, expired confirmation and unavailable responses.

### Example Demonstration — Emergency Patient Transportation

Consider an ambulance transporting a patient who requires emergency trauma care.

| Hospital | Estimated Travel Time | Reception Status | Decision |
|---|---:|---|---|
| Hospital A | 6 minutes | No response | Verification pending |
| Hospital B | 9 minutes | Confirmed | Recommended for dispatcher review |
| Hospital C | 12 minutes | Confirmation expired | Revalidation required |
| Hospital D | 15 minutes | Declined | Excluded from current selection |

**Recommended Destination: Hospital B**

Although Hospital A is geographically closer, Hospital B has provided a current, case-specific reception confirmation.

If Hospital B withdraws its confirmation during transportation, Saarthi initiates reassessment and presents alternative destinations for dispatcher review.

> All hospitals, patient details, travel times and operational responses in this example are illustrative. Hospital confirmation does not guarantee admission, treatment or bed allocation.

---

## 1. Project Overview

### Objective

To develop an intelligent emergency coordination system that enables ambulance operators to identify suitable hospitals, verify reception readiness and make informed transportation decisions while the ambulance remains in transit.

### Problem Statement

Emergency transportation involves more than identifying the nearest hospital.

A hospital may possess the required medical infrastructure but be temporarily unable to receive a particular patient due to resource constraints, operational limitations or changing availability.

Emergency healthcare coordination faces several challenges:

- Unverified hospital reception readiness.
- Fragmented communication between ambulances and hospitals.
- Outdated hospital availability information.
- Unnecessary hospital-to-hospital transfers.
- Delays in identifying suitable receiving facilities.
- Limited coordination when hospital availability changes.
- Excessive dependency on manual telephone communication.
- Lack of structured mechanisms for handling uncertain information.

Navigation applications can estimate travel time, while hospital directories can identify available facilities. However, these capabilities alone cannot establish whether a hospital is prepared to receive a specific emergency patient.

### Proposed Solution

Saarthi introduces an emergency coordination layer that combines:

1. Emergency incident registration.
2. Patient-specific hospital capability matching.
3. Travel-time-based hospital shortlisting.
4. Case-specific reception verification.
5. Evidence-aware readiness assessment.
6. Dynamic destination recommendations.
7. Confirmation expiry and revalidation.
8. Reception exception handling.
9. Dispatcher-controlled fallback coordination.

The platform supports emergency personnel in making informed destination decisions while preserving human oversight and operational accountability.

---

## 2. Key Features

| Feature | Description |
|---|---|
| Emergency Incident Management | Creates and manages simulated emergency cases |
| Dispatcher Dashboard | Centralises ambulance coordination and destination decisions |
| Hospital Capability Matching | Identifies hospitals based on reported patient requirements |
| Intelligent Hospital Shortlisting | Evaluates suitable facilities using capability and travel-time information |
| Hospital Reception Verification | Requests case-specific hospital acknowledgement |
| Evidence-Aware Reception | Evaluates the reliability and freshness of hospital information |
| Selective Verification | Prioritises verification requests where additional evidence is required |
| Decision Stability | Reduces unnecessary destination changes caused by minor information fluctuations |
| Reception Exception Protocol | Handles rejection, timeout, withdrawal and conflicting information |
| Dynamic Ambulance Routing | Displays routes and estimated arrival times |
| Hospital Portal | Enables hospitals to review and respond to incoming requests |
| Confirmation Expiry | Prevents outdated confirmations from being treated as current evidence |
| Live Communication | Synchronises operational updates using WebSockets |
| Fallback Coordination | Identifies alternative destinations when reception becomes uncertain |
| Role-Based Access Control | Separates dispatcher, hospital and ambulance responsibilities |
| Human-in-the-Loop Decisions | Preserves dispatcher authority over destination selection |

---

## 3. System Architecture

Saarthi follows a modular, event-driven client-server architecture that separates user interfaces, emergency coordination, routing services, hospital verification, decision-making and data persistence.

### 3.1 Architecture Diagram

```mermaid
flowchart TD

    subgraph UI["Frontend — React 19"]
        A["Dispatcher Dashboard"]
        B["Ambulance Interface"]
        C["Hospital Portal"]
    end

    D["FastAPI Application Server"]
    E["Clerk Authentication and RBAC"]

    subgraph ENGINE["UERP 2.0 Decision Engine"]
        F["Evidence-Aware Reception"]
        G["Selective Verification"]
        H["Decision Stability"]
        I["Reception Exception Protocol"]
    end

    subgraph SERVICES["External Services"]
        J["OSRM Routing API"]
        K["OpenStreetMap"]
    end

    L[("MongoDB Atlas")]
    M["WebSockets and Polling Fallback"]
    N["Destination Recommendation"]
    O["Dispatcher Approval"]

    A -->|"Emergency Case"| D
    B -->|"Operational Updates"| D
    C -->|"Hospital Response"| D

    D <-->|"Identity and Permissions"| E
    D <-->|"Case Data"| L
    D <-->|"Route and ETA"| J

    K -->|"Map Tiles"| B

    D --> F
    F --> G
    G --> H
    H --> I

    I --> N
    N --> O

    O --> M

    M -->|"Live Updates"| A
    M -->|"Approved Route"| B
    M -->|"Reception Request"| C
```

### 3.2 Architecture Layers

| Layer | Responsibility |
|---|---|
| Presentation Layer | Dispatcher dashboard, ambulance interface and hospital portal |
| Authentication Layer | User identity, permissions and role-based access |
| API Layer | Request validation, business operations and service coordination |
| Decision Intelligence Layer | UERP 2.0 rule-based decision processing |
| Verification Layer | Hospital acknowledgement, confirmation validity and conflict detection |
| Geospatial Layer | Hospital mapping, route calculation and ETA estimation |
| Communication Layer | Real-time synchronisation and polling fallback |
| Data Persistence Layer | Emergency incidents, hospital information and operational records |

### 3.3 End-to-End Workflow

```mermaid
flowchart TD

    A["Emergency Call Received"]
    B["Register Emergency Incident"]
    C["Dispatch Ambulance"]
    D["Identify Patient Requirements"]
    E["Shortlist Suitable Hospitals"]
    F["Request Hospital Confirmation"]
    G{"Hospital Ready?"}

    H["Evaluate Confirmation"]
    I{"Confirmation Valid?"}

    J["Recommend Destination"]
    K["Dispatcher Approval"]
    L["Share Route and ETA"]
    M{"Readiness Changed?"}

    N["Patient Handover"]
    O["Select Alternative Hospital"]
    P["Revalidate Confirmation"]
    Q{"Alternative Available?"}
    R["Manual Dispatcher Escalation"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G

    G -->|Confirmed| H
    G -->|Declined or Timeout| Q

    H --> I

    I -->|Yes| J
    I -->|No| P

    P --> F

    J --> K
    K --> L
    L --> M

    M -->|No| N
    M -->|Yes| P

    Q -->|Yes| O
    Q -->|No| R

    O --> F
```

### 3.4 Information Flow

| Source | Information | Destination |
|---|---|---|
| Dispatcher | Emergency details and reported care requirements | Backend |
| Backend | Hospital capability requirements | Database |
| Database | Hospital information and case records | Decision Engine |
| Routing API | Distance, route geometry and ETA | Backend |
| Backend | Reception verification request | Hospital Portal |
| Hospital Portal | Confirmation, rejection or availability update | UERP 2.0 |
| UERP 2.0 | Destination recommendation and uncertainty indicators | Dispatcher |
| Dispatcher | Approved destination | Ambulance Interface |
| WebSockets | Operational status updates | Connected Interfaces |

Hospital verification is designed to occur alongside transportation to avoid introducing unnecessary waiting periods.

---

## 4. Technology Stack

### Core Stack

| Category | Technology |
|---|---|
| Frontend Framework | React 19 |
| Programming Language | JavaScript |
| Build Configuration | Create React App + CRACO |
| Styling | Tailwind CSS |
| Client-Side Routing | React Router 7 |
| Server State Management | TanStack Query |
| Mapping | Leaflet + React-Leaflet |
| Typography | Self-hosted Lexend |
| Backend Language | Python 3.12 |
| Backend Framework | FastAPI |
| ASGI Server | Uvicorn |
| Data Validation | Pydantic v2 |
| Database | MongoDB Atlas |
| Database Driver | Motor / PyMongo Async |
| Decision Engine | UERP 2.0 |

### APIs, Tools and Deployment

| Category | Technology |
|---|---|
| Authentication | Clerk |
| Identity Verification | Clerk JWKS / Backend API |
| Access Management | Role-Based Access Control |
| Geospatial Data | OpenStreetMap |
| Routing API | OSRM |
| Real-Time Communication | WebSockets |
| Communication Fallback | Three-second HTTP Polling |
| Routing Fallback | Stored Route Data |
| Backend Testing | Pytest |
| Frontend Testing | Jest |
| Development Environment | Emergent, Antigravity, Local Development |
| Demo Deployment | Vercel |
| Version Control | Git and GitHub |

### Technology Components

![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![JavaScript](https://img.shields.io/badge/JavaScript-323330?style=for-the-badge&logo=javascript&logoColor=F7DF1E)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-06B6D4?style=for-the-badge&logo=tailwindcss&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-47A248?style=for-the-badge&logo=mongodb&logoColor=white)
![Leaflet](https://img.shields.io/badge/Leaflet-199900?style=for-the-badge&logo=leaflet&logoColor=white)
![OpenStreetMap](https://img.shields.io/badge/OpenStreetMap-7EBC6F?style=for-the-badge&logo=openstreetmap&logoColor=white)
![Clerk](https://img.shields.io/badge/Clerk-6C47FF?style=for-the-badge&logo=clerk&logoColor=white)
![Vercel](https://img.shields.io/badge/Vercel-000000?style=for-the-badge&logo=vercel&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)

---

## 5. UERP 2.0 Decision Engine

### Uncertainty-Aware Emergency Reception Protocol

UERP 2.0 is the core decision-making mechanism of Saarthi.

It evaluates hospital reception evidence, operational uncertainty and destination suitability through deterministic, explainable Python rule engines.

The central question addressed by UERP is:

> **Can this hospital receive this particular patient at the expected time of arrival, based on the currently available evidence?**

### 5.1 Core Decision Engines

| Engine | Primary Responsibility |
|---|---|
| Evidence-Aware Reception | Evaluates the validity, source, consistency and freshness of reception information |
| Selective Verification | Determines when additional hospital confirmation is required |
| Decision Stability | Prevents unnecessary route changes caused by minor fluctuations |
| Reception Exception Protocol | Handles rejection, timeouts, confirmation withdrawal and contradictory evidence |

### 5.2 Decision Processing Pipeline

```mermaid
flowchart TD

    A["Emergency Incident"]
    B["Patient Requirement Assessment"]
    C["Hospital Capability Matching"]
    D["Travel Time Evaluation"]
    E["Evidence-Aware Reception"]
    F["Selective Verification"]
    G{"Reliable Confirmation?"}

    H["Decision Stability Evaluation"]
    I["Destination Recommendation"]
    J["Dispatcher Review"]

    K["Reception Exception Protocol"]
    L["Reverification or Alternative Search"]
    M["Manual Escalation"]

    A --> B
    B --> C
    C --> D
    D --> E
    E --> F
    F --> G

    G -->|Yes| H
    H --> I
    I --> J

    G -->|No| K
    K --> L
    L -->|Alternative Found| E
    L -->|No Suitable Alternative| M
```

### 5.3 Evidence-Aware Reception

Hospital information is evaluated according to its relevance and reliability.

| Evidence | Interpretation |
|---|---|
| Current Case-Specific Confirmation | Hospital has acknowledged the current emergency case |
| General Hospital Availability | Supporting information requiring case-specific verification |
| Pending Response | Reception readiness remains uncertain |
| Expired Confirmation | Previously received evidence requires revalidation |
| Conflicting Information | Additional verification is required |
| Explicit Rejection | Hospital cannot receive the current case |
| Withdrawn Confirmation | Previously accepted reception status requires reassessment |

### 5.4 Selective Verification

Continuous verification of every hospital can introduce communication overhead and unnecessary operational delays.

Selective Verification prioritises situations where:

- Hospital information is incomplete.
- Existing confirmation has expired.
- A previously confirmed hospital changes its response.
- Conflicting evidence is detected.
- A suitable alternative destination requires confirmation.
- The estimated arrival context changes materially.

### 5.5 Decision Stability

Frequent destination changes can introduce confusion among ambulance crews and dispatchers.

The Decision Stability engine evaluates whether new information justifies reconsidering an existing destination.

Relevant factors include:

- Hospital reception status.
- Confirmation validity.
- Current transportation progress.
- Alternative hospital suitability.
- Changes in estimated travel time.
- Newly reported operational restrictions.

Minor fluctuations should not independently trigger unnecessary destination changes.

### 5.6 Reception Exception Protocol

| Exception | Proposed System Response |
|---|---|
| Hospital Rejection | Evaluate the next suitable hospital |
| Response Timeout | Mark readiness as unknown and initiate fallback verification |
| Expired Confirmation | Request fresh acknowledgement |
| Conflicting Information | Flag the inconsistency for dispatcher review |
| Confirmation Withdrawal | Reassess the approved destination |
| Routing API Failure | Retrieve stored route information when available |
| Communication Failure | Switch to polling fallback |
| No Suitable Hospital Available | Escalate to manual dispatcher coordination |

### 5.7 Artificial Intelligence and Machine Learning

Saarthi intentionally uses deterministic, auditable decision logic.

The current implementation does not use:

- Large Language Models.
- Generative AI for emergency decisions.
- Machine learning-based medical diagnosis.
- Black-box clinical prediction models.
- Autonomous patient triage.
- Automated treatment recommendations.

This design prioritises:

- Explainability.
- Reproducibility.
- Operational transparency.
- Predictable decision behaviour.
- Human accountability.
- Easier verification and testing.

Every destination recommendation remains subject to dispatcher review.

---

## 6. Project Structure

The following represents the logical organisation of the application. Exact directory and file names may vary across repository versions.

```text
Saarthi/
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── dashboards/
│   │   ├── maps/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── authentication/
│   │   └── utils/
│   │
│   └── package.json
│
├── backend/
│   ├── API and Application Server
│   ├── Authentication and RBAC
│   ├── Database Operations
│   ├── Hospital Management
│   ├── Emergency Incident Management
│   ├── Routing Services
│   ├── WebSocket Communication
│   │
│   ├── UERP Decision Engines
│   │   ├── Evidence-Aware Reception
│   │   ├── Selective Verification
│   │   ├── Decision Stability
│   │   └── Reception Exception Protocol
│   │
│   ├── Tests
│   └── requirements.txt
│
├── Documentation
└── README.md
```

---

## 7. Installation and Configuration

### 7.1 Prerequisites

Ensure the following dependencies are available:

- Node.js
- npm or Yarn
- Python 3.12
- MongoDB Atlas development database
- Clerk development account
- Git
- Internet connectivity for external mapping and routing services

### 7.2 Clone the Repository

```bash
git clone <repository-url>

cd <repository-folder>
```

### 7.3 Backend Configuration

Navigate to the backend directory.

```bash
cd backend
```

Create a virtual environment.

```bash
python -m venv .venv
```

Activate the virtual environment.

**Windows PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source .venv/bin/activate
```

Install dependencies.

```bash
python -m pip install -r requirements.txt
```

Configure the required backend environment variables using the repository's environment configuration.

| Configuration | Purpose |
|---|---|
| MongoDB Connection URI | Database connectivity |
| Database Name | Application data storage |
| Clerk Secret Key | Backend identity verification |
| Clerk JWKS URL | Authentication token verification |
| OSRM Endpoint | Route calculation |
| Allowed Origins | Frontend and backend communication |

### 7.4 Frontend Configuration

Navigate to the frontend directory in a separate terminal.

```bash
cd frontend
```

Install dependencies using the package manager specified by the repository.

```bash
npm install
```

Configure the frontend API URL and Clerk publishable key.

### 7.5 Run the Application

**Backend**

```bash
python -m uvicorn server:app --reload
```

**Frontend**

```bash
npm start
```

### 7.6 Production Build

```bash
npm run build
```

> The installation commands assume a conventional React and FastAPI project structure. Verify the package manager, environment variable names and application entry point against the repository before execution.

Never commit private API credentials, database connection strings or authentication secrets.

---

## 8. Testing and Validation

### Backend Testing

```bash
python -m pytest
```

### Frontend Testing

```bash
npm test -- --watchAll=false
```

### Validation Scenarios

| Test Scenario | Expected Behaviour |
|---|---|
| Emergency Incident Creation | Incident is registered successfully |
| Hospital Capability Matching | Relevant hospitals are shortlisted |
| Valid Hospital Confirmation | Hospital becomes eligible for recommendation |
| Confirmation for Different Incident | Current incident remains unconfirmed |
| Hospital Rejection | Alternative hospital evaluation begins |
| Expired Confirmation | Revalidation is requested |
| Hospital Response Timeout | Reception status remains uncertain |
| Conflicting Evidence | Dispatcher receives a verification alert |
| Minor ETA Fluctuation | Unnecessary destination switching is avoided |
| Hospital Withdrawal | Destination is reassessed |
| Routing API Failure | Stored route fallback is evaluated |
| WebSocket Disconnection | Polling fallback is activated |
| Unauthorised Access | Restricted operations are denied |
| No Suitable Hospital | Dispatcher escalation is initiated |

### Validation Scope

The testing strategy focuses on:

- Functional correctness.
- Decision consistency.
- Rule-engine behaviour.
- API response validation.
- Authentication and authorisation.
- Exception recovery.
- Communication reliability.
- User interface interaction.

The scenarios above represent expected acceptance criteria. Automated test results and real-world clinical outcomes have not been independently verified.

---

## 9. Deployment

Saarthi provides a publicly accessible demonstration through Vercel.

**Live Application: [Saarthi](https://saarthi-route.vercel.app)**

| Environment | Purpose |
|---|---|
| Local Development | Application development and debugging |
| Emergent | Prototype development and preview |
| Antigravity | Development assistance and application refinement |
| Vercel | Public demonstration |
| Production Infrastructure | Pending operational validation |

### Deployment Considerations

- Frontend environment configuration.
- Backend API connectivity.
- Database access management.
- Authentication configuration.
- WebSocket compatibility.
- Routing service availability.
- Error monitoring and recovery.
- Separation of demonstration and production data.

The public deployment is intended for prototype evaluation and demonstration purposes.

---

## 10. Business Opportunity

### Target Customer Segments

| Customer Segment | Potential Use Case |
|---|---|
| Private Ambulance Operators | Coordinate emergency transportation and hospital reception |
| Hospital Networks | Manage incoming emergency cases across multiple facilities |
| Government Emergency Services | Coordinate regional ambulance and hospital operations |
| Emergency Dispatch Centres | Centralise destination selection and verification |
| Healthcare Infrastructure Providers | Integrate reception verification into existing platforms |
| Municipal Healthcare Authorities | Improve regional emergency coordination |

### Value Proposition

Saarthi aims to reduce operational uncertainty during emergency patient transportation by providing a unified platform for hospital verification, destination assessment and ambulance coordination.

### Proposed Business Model

Saarthi follows a proposed Business-to-Business and Business-to-Government SaaS model.

| Revenue Stream | Description |
|---|---|
| Institutional Subscription | Recurring subscription for ambulance operators and hospitals |
| Fleet-Based Pricing | Pricing based on the number of connected ambulances |
| Hospital Network Licensing | Multi-facility coordination platform |
| Enterprise Integration | Integration with existing healthcare and dispatch infrastructure |
| Government Partnerships | Regional and municipal emergency coordination deployments |
| Maintenance and Support | Infrastructure management, training and technical assistance |

These represent proposed commercial opportunities. Pricing, institutional demand and partnerships remain subject to market validation.

---

## 11. Why Saarthi?

Most emergency transportation decisions involve three independent questions:

- Where is the nearest hospital?
- Which hospital possesses the required medical capabilities?
- Which hospital is currently prepared to receive this specific patient?

Saarthi brings these questions together within a coordinated decision workflow.

### Competitive Differentiation

| Capability | Basic Navigation | Hospital Directory | Saarthi |
|---|:---:|:---:|:---:|
| Hospital Location | Yes | Yes | Yes |
| Route and ETA | Yes | Varies | Yes |
| Hospital Capability Information | Limited | Yes | Yes |
| Case-Specific Confirmation | No | Varies | Yes |
| Confirmation Expiry | No | Varies | Yes |
| Evidence Conflict Detection | No | Varies | Yes |
| Selective Verification | No | Varies | Yes |
| Decision Stability | No | Varies | Yes |
| Reception Exception Handling | No | Varies | Yes |
| Coordinated Fallback | Limited | Varies | Yes |

This comparison illustrates the intended functional scope of Saarthi against generic product categories. Individual commercial platforms may offer additional capabilities.

### Unique Selling Proposition

**Uncertainty-Aware Emergency Reception Protocol — UERP 2.0**

Saarthi combines:

- Case-specific hospital acknowledgement.
- Time-sensitive reception verification.
- Evidence freshness evaluation.
- Selective revalidation.
- Decision stability.
- Structured exception handling.
- Dispatcher-controlled destination changes.

### Proposed Pilot

| Parameter | Proposed Target |
|---|---|
| Initial Deployment | Mumbai Metropolitan Region |
| Dispatch Centres | 1 |
| Participating Hospitals | 3–5 |
| Initial Evaluation | Simulated and shadow-mode operations |
| Comparison Baseline | Existing manual dispatch coordination |
| Primary Success Metric | Hospital destination selection time |
| Target Improvement | 20% reduction in median selection time |
| Secondary Success Metric | Avoidable secondary transfers |
| Target Improvement | 15% relative reduction |
| Safety Monitoring | Incorrect confirmations and dispatch delays |

The proposed pilot would assess operational feasibility, hospital participation, verification reliability and dispatcher usability.

These are proposed evaluation targets and have not yet been validated through real-world deployment.

---

## 12. Privacy, Security and Regulatory Scope

Saarthi is an independent emergency healthcare coordination prototype.

### Security Architecture

- Clerk-based authentication.
- Role-Based Access Control.
- Backend identity verification.
- API request validation.
- Environment-based credential management.
- Separation of user responsibilities.

### Demonstration Scope

The current prototype does not:

- Perform medical diagnosis.
- Prescribe treatment.
- Guarantee hospital admission.
- Reserve actual hospital beds.
- Replace emergency medical professionals.
- Independently authorise patient transportation.
- Establish verified live hospital availability.
- Operate as an official government emergency service.

### Production Considerations

Future deployment involving real patient information would require:

- Appropriate data-protection assessment.
- Healthcare institution agreements.
- Patient information minimisation.
- Secure communication infrastructure.
- Access control and audit logging.
- Data retention and deletion policies.
- Operational and clinical governance.
- Security assessment and incident response planning.

All demonstration scenarios should use synthetic patient information.

---

## 13. Current Limitations

- Hospital availability and emergency cases are simulated for demonstration.
- Live hospital information system integrations are unavailable.
- Hospital participation and response reliability remain unvalidated.
- Routing estimates depend on external service availability.
- Stored route information may become outdated.
- Network interruptions can delay operational updates.
- Government ambulance infrastructure integration remains pending.
- Real-world clinical and operational impact has not been established.
- Production-grade infrastructure and security validation remain pending.
- The platform depends on human participation for case-specific reception confirmation.

---

## 14. Future Development

### Phase 1 — Prototype Enhancement

- Improve dispatcher and hospital interface usability.
- Expand emergency simulation scenarios.
- Strengthen reception verification rules.
- Improve exception handling.
- Introduce comprehensive automated testing.

### Phase 2 — Operational Validation

- Conduct controlled dispatcher usability studies.
- Validate confirmation expiry and escalation thresholds.
- Introduce phone-based hospital verification.
- Evaluate low-connectivity performance.
- Conduct hospital participation assessments.

### Phase 3 — Institutional Integration

- Integrate authorised Hospital Information Systems.
- Explore Emergency Medical Service integrations.
- Introduce approved hospital capability data sources.
- Develop regional ambulance fleet coordination.
- Strengthen infrastructure monitoring and auditability.

### Phase 4 — Scalable Emergency Coordination

- Expand to additional cities and hospital networks.
- Introduce multilingual interfaces.
- Develop regional emergency coordination dashboards.
- Explore predictive operational analytics using validated datasets.
- Evaluate integration with public emergency response infrastructure.

Future expansion will depend on institutional participation, technical feasibility, privacy requirements, regulatory assessment and clinical governance.

---

## 15. Team and Contribution

### Project Contributors

**[Sanika Chougule](https://github.com/sanika-py)**  
Project Contributor

### Project Areas of Contribution

- Emergency healthcare ecosystem research.
- Problem identification and feasibility assessment.
- Business model and product strategy.
- UERP 2.0 decision engine conceptualisation.
- System architecture and workflow design.
- Full-stack prototype development.
- User interface and experience refinement.
- Testing, documentation and deployment.

<!-- Add remaining team members and their individual contributions here. -->

---

## 16. Project Status

Saarthi is an independently developed emergency healthcare coordination prototype demonstrating the end-to-end journey from emergency incident registration to hospital verification, destination assessment and simulated patient handover.

The current implementation focuses on operational uncertainty, explainable decision-making and coordinated emergency transportation.

| Component | Project Status |
|---|---|
| Public Demonstration | Deployed on Vercel |
| Dispatcher Interface | Prototype |
| Hospital Portal | Prototype |
| Ambulance Interface | Prototype |
| UERP 2.0 | Rule-Based Prototype |
| Routing and Mapping | Prototype Integration |
| Live Hospital Integration | Future Development |
| Government EMS Integration | Future Development |
| Clinical Validation | Pending |
| Production Deployment | Pending |

---

## References

1. **Prehospital Notification of Injured Patients Presenting to a Trauma Centre in India: A Prospective Cohort Study (2020)**  
   Research on prehospital communication and emergency reception preparedness.  
   [Read Research Paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC7311027/)

2. **Factors Associated with the Difficulty in Hospital Acceptance at the Scene by Emergency Medical Service Personnel (2016)**  
   Population-based research investigating hospital acceptance difficulties in emergency transportation.  
   [Read Research Paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC5093624/)

3. **OpenStreetMap Contributors**  
   Open geospatial data supporting mapping and geographical information visualisation.  
   [Dataset and Attribution](https://www.openstreetmap.org/copyright)

---

## Disclaimer

Saarthi is an educational and hackathon prototype developed to demonstrate emergency healthcare coordination concepts.

It is not intended for real-world emergency dispatch, medical diagnosis, autonomous clinical decision-making or guaranteed hospital admission.

All operational decisions in real emergency situations must remain under the authority of qualified medical professionals and authorised emergency response personnel.

---

**Project:** Saarthi

**Hackathon:** Singularity 2.0

**Problem Statement:** PS-01 — Emergency Healthcare Coordination and Intelligent Ambulance Routing

**Core Innovation:** Uncertainty-Aware Emergency Reception Protocol (UERP 2.0)

**Live Demonstration:** [Launch Saarthi →](https://saarthi-route.vercel.app)

---

<div align="center">

### Saarthi

**Verify readiness. Coordinate care. Reduce uncertainty.**

</div>
