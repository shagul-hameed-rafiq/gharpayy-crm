# Gharpayy Lead Management CRM — MVP

## Project Overview

This project implements a **Minimum Viable Product (MVP)** for a Lead Management CRM designed for **Gharpayy**, a platform that helps students and professionals find PG accommodations in Bangalore.

Currently, leads arrive from multiple channels such as:

* WhatsApp inquiries
* Website forms
* Social media
* Phone calls

Managing these leads manually creates operational issues such as:

* Leads not being captured centrally
* Multiple agents responding to the same lead
* No clear ownership
* Poor follow-up tracking
* Lack of visibility into conversion metrics

This CRM system solves these problems by providing a **centralized platform to capture, assign, track, and convert leads efficiently.**

---

# Core Features Implemented

### 1. Lead Capture

Leads can be captured through a form and stored in the system.

Each lead contains:

* Name
* Phone number
* Lead source (WhatsApp, Webform, etc.)
* Assigned agent
* Lead status
* Timestamp

API:

```
POST /api/leads
```

Validation ensures that **name, phone, and source are required fields.**

---

### 2. Automatic Lead Assignment

A **Round-Robin algorithm** automatically assigns incoming leads to agents.

This ensures:

* Fair distribution of workload
* Clear ownership of each lead

Assignment activity is recorded in the **activity timeline**.

---

### 3. Lead Pipeline Management

Leads move through the following pipeline stages:

```
New Lead
Contacted
Requirement Collected
Property Suggested
Visit Scheduled
Visit Completed
Booked
Lost
```

Agents can update stages through:

```
PUT /api/leads/{id}/stage
```

The pipeline is visualized in a **Kanban-style board** in the frontend.

---

### 4. Visit Scheduling

Agents can schedule property visits for leads.

Visit details include:

* Property name
* Visit date
* Visit time
* Outcome

API:

```
POST /api/visits
```

A calendar interface allows agents to manage upcoming visits.

---

### 5. Dashboard Analytics

The dashboard provides high-level metrics including:

* Total leads
* Leads by stage
* Visits scheduled today
* Booking conversions

API:

```
GET /api/dashboard/summary
```

---

### 6. Activity Timeline

All lead actions are logged in the activity timeline including:

* Auto assignment
* Pipeline updates
* Visit scheduling

This provides complete visibility into lead history.

---

# System Architecture

```
React + TypeScript (Frontend)
        │
        │ REST API
        ▼
Flask Backend (Business Logic)
        │
        │ ORM
        ▼
SQLite Database
```

### Frontend

* Built with **React + TypeScript**
* Uses **Ant Design** for UI components
* Implements Dashboard, Pipeline Board, Lead List, and Visit Scheduler

### Backend

* Built with **Flask**
* Handles business logic including lead assignment and pipeline updates

### Database

* **SQLite** used for MVP simplicity
* Stores leads, agents, visits, and activity logs

---

# Database Schema

### Agents

Stores sales agents.

Fields:

* id
* name
* email

---

### Leads

Stores lead information.

Fields:

* id
* name
* phone
* source
* status
* assigned_agent_id
* created_at

---

### Visits

Stores scheduled property visits.

Fields:

* id
* lead_id
* property_name
* visit_date
* visit_time
* outcome

---

### Activities

Stores lead activity timeline.

Fields:

* id
* lead_id
* actor
* activity_type
* timestamp

---

# Running the Project

## Backend Setup

```
cd backend
python -m venv venv
venv\Scripts\activate
pip install flask flask_sqlalchemy flask_cors
python app.py
```

Backend runs at:

```
http://127.0.0.1:5000
```

---

## Frontend Setup

```
cd frontend
npm install
npm run dev
```

Frontend runs at:

```
http://localhost:5173
```

---

# Demo Workflow

1. Capture a new lead
2. Lead is automatically assigned to an agent
3. Move the lead through the pipeline stages
4. Schedule a property visit
5. View updates in the dashboard analytics

---

# Future Improvements

For production deployment, the system can be extended with:

* PostgreSQL instead of SQLite
* Authentication and role-based access
* WhatsApp Business API integration
* Background job processing for follow-up reminders
* Advanced analytics dashboards
* Cloud deployment with Docker and Kubernetes

---

# Conclusion

This MVP demonstrates how a structured CRM system can help Gharpayy:

* Capture leads reliably
* Assign ownership automatically
* Track the entire sales pipeline
* Improve follow-up efficiency
* Gain visibility into lead conversion performance

The system architecture is designed to be **scalable and extensible** for future production use.
