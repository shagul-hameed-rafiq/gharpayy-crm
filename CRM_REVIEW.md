# Gharpayy CRM MVP — Senior Product Engineer Review

Reviewed: 10 March 2026
Stack: React + TypeScript + Vite + Ant Design | Flask + SQLAlchemy | SQLite

---
## SECTION 1 — Assignment Requirement Verification

| Requirement         | Status         | Notes                                                                           |
|---------------------|----------------|---------------------------------------------------------------------------------|
| Lead Capture        | SATISFIED      | POST /api/leads with name/phone/source validation on both FE + BE               |
| Auto Assignment     | SATISFIED      | Round-robin via system_settings.last_assigned_agent_id — survives restarts      |
| Pipeline Mgmt       | SATISFIED      | 8-stage pipeline, PUT /api/leads/:id/stage, Kanban board in UI                  |
| Visit Scheduling    | SATISFIED      | POST /api/visits with ISO datetime visit_start                                  |
| Analytics Dashboard | SATISFIED      | Total leads, visits today, bookings, conversion rate, by-stage breakdown        |
| Activity Timeline   | SATISFIED      | All events logged with actor, type, and JSON payload                            |

Verdict: 6/6 core requirements met. This is a complete, working MVP.

The round-robin implementation using a persistent system_settings table (not in-memory)
is a mature design choice. A weaker submission would have used a global Python variable
and silently broken on every server restart.

---
## SECTION 2 — System Architecture Evaluation

### Strengths

1. CLEAN SEPARATION OF CONCERNS
   Backend is pure REST API. Frontend is pure consumer. Fully decoupled.
   Swapping the frontend framework or scaling the backend independently both require zero rework.

2. REST API DESIGN IS TEXTBOOK CORRECT
   GET  /api/leads          collection read
   POST /api/leads          collection create
   GET  /api/leads/:id      resource read
   PUT  /api/leads/:id/stage  sub-resource update
   POST /api/leads/:id/assign  action on resource
   This is how senior engineers structure APIs.

3. ROUND-ROBIN IS STATELESS-SAFE
   Persisting last_assigned_agent_id in the database means assignment logic is durable.
   An in-memory approach would silently fail in production.

4. ACTIVITY LOG AS LIGHTWEIGHT EVENT SOURCING
   Every action logged with JSON payload. Textbook observability thinking.
   Complete auditability of what happened, when, and by whom.

5. NORMALIZED DATABASE SCHEMA
   leads.assigned_agent_id is a proper FK to agents.id
   No denormalized strings stored in the DB. Data integrity is correct.

6. CORS CONFIGURED GLOBALLY
   Frontend and backend can be deployed on separate domains/ports with zero config change.

### Architecture Score: 8.5 / 10

---
### Weaknesses

1. NO AUTHENTICATION (Day 1 production blocker)
   Any client can call any endpoint. Even an API key check would demonstrate awareness.

2. SQLITE NOT SAFE FOR CONCURRENT WRITES
   File-level locking = race condition in round-robin if two agents submit simultaneously.
   Fix: PostgreSQL + SELECT FOR UPDATE on the assignment row.

3. NO INPUT SANITIZATION BEYOND NULL CHECKS
   Phone format not validated. Email not checked.
   Use marshmallow or pydantic for request schema validation.

4. MONOLITHIC App.tsx (400 lines)
   All views in one file. Extract DashboardView, LeadsTable, KanbanBoard, VisitScheduler.
   Takes 30 minutes and looks far more professional.

5. datetime.utcnow() DEPRECATED IN PYTHON 3.12+
   Replace with datetime.now(timezone.utc) everywhere.

6. NO .env CONFIG MANAGEMENT
   SQLALCHEMY_DATABASE_URI is hardcoded. Use python-dotenv.

---
## SECTION 3 — UI/UX Improvements

### 3.1 Dashboard
- Add trend subtitle: "Up 2 new leads today" computed from leads.created_at already in state
- Replace "Leads by Stage" text list with @ant-design/plots bar chart (already in package.json!)
- Replace "Recent Activity" <List> with <Ant Timeline> with color-coded dots per event type
- Add "Agent Workload" progress bar card — computed from existing fetched data (zero new API calls)

### 3.2 Lead Management Page
- Search bar above table: <Input.Search> for client-side filter on leads array
- Stage filter tabs: All / New Lead / Contacted / Booked / Lost
- Source column: replace <Tag> with icon+label (WhatsApp=green, Webform=blue, Calendly=purple)
- Status column: replace Badge with colored pill badges (see token system below)
  New Lead   bg:#ede9fe text:#7c3aed
  Contacted  bg:#dbeafe text:#1d4ed8
  Booked     bg:#dcfce7 text:#15803d
  Lost       bg:#fee2e2 text:#b91c1c
- Simplify Actions: one "Manage" button opens detail modal; remove inline stage Select from row

### 3.3 Kanban Board
- Color strip across top of each column per stage
  New Lead=#6366f1  Contacted=#0ea5e9  Booked=#22c55e  Lost=#ef4444  Others=#f59e0b
- Richer cards: agent initials avatar, "Created X days ago" (dayjs already installed), source icon
- Empty column ghost state: dashed border card with "No leads in this stage"
- Drag-and-drop: @hello-pangea/dnd, onDragEnd calls PUT /api/leads/:id/stage (1 day of work)

### 3.4 Subtle UI Upgrades
  Background:  #f8fafc  (more modern than #f0f2f5)
  Sidebar:     #0f172a  (near-black slate)
  Primary:     #5046e4  (indigo — more premium than antd default blue)
  Card shadow: 0 1px 3px rgba(0,0,0,0.06)
  Card radius: 12px

  Typography — add to index.css:
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700');
  body { font-family: 'Inter', -apple-system, sans-serif; -webkit-font-smoothing: antialiased; }

---
## SECTION 4 — Three High-Impact Small Features

### Feature 1: Quick Lead Notes (1–2 hours)
  Add <TextArea> in Lead Detail modal with "Save Note" button.
  Calls PUT /api/leads/:id with { notes: "..." } — THE ENDPOINT ALREADY EXISTS.
  Why: Shows awareness of real agent workflows. Agents take notes constantly.

### Feature 2: Follow-Up Due Date + Overdue Indicator (2–3 hours)
  Add optional follow_up_date DatePicker in Add Lead form.
  In leads table: if follow_up_date < today, show red "Overdue" badge.
  Migration: ALTER TABLE leads ADD COLUMN follow_up_date DATE;
  Why: CRM is about time-sensitive follow-ups. Shows domain understanding.

### Feature 3: Export to CSV (45 minutes, zero backend changes)
  npm install xlsx
  const exportCSV = () => {
    const rows = leads.map(l => ({
      Name: l.name, Phone: l.phone, Source: l.source,
      Stage: l.status, Agent: l.assigned_agent_name,
      Created: dayjs(l.created_at).format('DD MMM YYYY'),
    }));
    const ws = utils.json_to_sheet(rows);
    const wb = utils.book_new();
    utils.book_append_sheet(wb, ws, 'Leads');
    writeFile(wb, 'gharpayy_leads.csv');
  };
  Why: #1 feature every startup ops team asks for on Day 1. Shows product thinking.

---
## SECTION 5 — How to Present This to Impress the Company

### Opening Statement (Say This Exactly)
"I designed and built a full-stack Lead Management CRM for Gharpayy's core operational
problem — leads arriving through WhatsApp, webforms, and calls with no central tracking.
The system captures leads, assigns them via a stateless-safe round-robin algorithm that
persists across restarts, tracks an 8-stage pipeline on a Kanban board, logs every action
in an audit trail, and surfaces analytics on a real-time dashboard."

### Talking Points That Signal Seniority
  "Round-robin reads from the DB, not memory — survives restarts"
    → Signals: reliability / distributed systems awareness

  "Activities store JSON payloads — flexible schema without migrations"
    → Signals: lightweight event sourcing

  "CORS is global — FE and BE can deploy to separate infra independently"
    → Signals: deployment architecture

  "Frontend is pure REST consumer — swap for mobile with zero backend change"
    → Signals: separation of concerns

  "SQLite for MVP — swapping to PostgreSQL is a one-line ORM config change"
    → Signals: scalability thinking

  "Validation on both form and API — API is always the source of truth"
    → Signals: defense-in-depth

### Demo Flow (5 Minutes)
  1. [30s] Open Dashboard → "Ops manager view. Everything at a glance."
  2. [60s] Capture two leads → Rahul gets first, Sneha gets second → "Round-robin. Persistent."
  3. [60s] Change stage → Show Activity Timeline updates → "Full auditability."
  4. [45s] Schedule a visit → Show Visits Today increments on dashboard
  5. [45s] Show Kanban board → Move a card to a new column
  6. [30s] Show README architecture diagram → "Three tiers. Fully decoupled."

### When Asked "What Would You Improve for Production"
"Three things immediately: swap SQLite for PostgreSQL to eliminate write-lock race conditions.
Add JWT authentication so agents have role-based access. And containerize with Docker so
both services can be deployed and scaled independently. The ORM abstraction means the
database swap is a one-line config change — that was intentional."

---
## Final Assessment

  Requirement fulfilment : 10/10 — All 6 features delivered and verifiable
  System design          :  8.5/10 — Clean REST API, durable state, normalized schema
  Code quality           :  7.5/10 — Works well; split App.tsx + add validation library
  Product thinking       :  8/10  — Round-robin + activity log shows CRM domain knowledge
  UI polish              :  6.5/10 — Functional but generic; Section 3 changes fix this
  OVERALL                :  8.1/10 — Strong submission. Would pass most startup reviews.

Bottom line:
This is not a tutorial clone. You understood the domain problem, designed a real schema
with proper foreign keys, made deliberate architectural decisions, and delivered a working
demonstrable system. Apply the Section 3 and 4 improvements before submission and this
becomes an excellent submission, not just a good one.

To run backend locally:

cd backend
python app.py
