"""
Gharpayy Lead Management CRM — Backend API
Flask + SQLAlchemy + SQLite
"""

import json
from datetime import datetime, date

from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS

# ─── App Configuration ──────────────────────────────────────────────────────────

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///gharpayy.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
CORS(app)

# ─── Models ──────────────────────────────────────────────────────────────────────


class Agent(db.Model):
    __tablename__ = "agents"

    id         = db.Column(db.Integer, primary_key=True)
    name       = db.Column(db.String(100), nullable=False)
    email      = db.Column(db.String(100))
    phone      = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id":         self.id,
            "name":       self.name,
            "email":      self.email,
            "phone":      self.phone,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class Lead(db.Model):
    __tablename__ = "leads"

    id                = db.Column(db.Integer, primary_key=True)
    name              = db.Column(db.String(100), nullable=False)
    phone             = db.Column(db.String(20), nullable=False)
    email             = db.Column(db.String(100))
    source            = db.Column(db.String(50), nullable=False)
    budget            = db.Column(db.String(50))
    location          = db.Column(db.String(100))
    status            = db.Column(db.String(50), default="New Lead")
    assigned_agent_id = db.Column(db.Integer, db.ForeignKey("agents.id"))
    created_at        = db.Column(db.DateTime, default=datetime.utcnow)
    last_activity_at  = db.Column(db.DateTime, default=datetime.utcnow)
    notes             = db.Column(db.Text)
    priority          = db.Column(db.String(20))

    assigned_agent = db.relationship("Agent", backref="leads", lazy=True)

    def to_dict(self):
        return {
            "id":                  self.id,
            "name":                self.name,
            "phone":               self.phone,
            "email":               self.email,
            "source":              self.source,
            "budget":              self.budget,
            "location":            self.location,
            "status":              self.status,
            "assigned_agent_id":   self.assigned_agent_id,
            "assigned_agent_name": self.assigned_agent.name if self.assigned_agent else None,
            "created_at":          self.created_at.isoformat() if self.created_at else None,
            "last_activity_at":    self.last_activity_at.isoformat() if self.last_activity_at else None,
            "notes":               self.notes,
            "priority":            self.priority,
        }


class Visit(db.Model):
    __tablename__ = "visits"

    id            = db.Column(db.Integer, primary_key=True)
    lead_id       = db.Column(db.Integer, db.ForeignKey("leads.id"), nullable=False)
    agent_id      = db.Column(db.Integer, db.ForeignKey("agents.id"))
    property_name = db.Column(db.String(100), nullable=False)
    visit_start   = db.Column(db.DateTime, nullable=False)
    visit_end     = db.Column(db.DateTime)
    outcome       = db.Column(db.String(50), default="Scheduled")
    notes         = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    lead  = db.relationship("Lead", backref="visits", lazy=True)
    agent = db.relationship("Agent", backref="visits", lazy=True)

    def to_dict(self):
        return {
            "id":            self.id,
            "lead_id":       self.lead_id,
            "agent_id":      self.agent_id,
            "property_name": self.property_name,
            "visit_start":   self.visit_start.isoformat() if self.visit_start else None,
            "visit_end":     self.visit_end.isoformat() if self.visit_end else None,
            "outcome":       self.outcome,
            "notes":         self.notes,
            "created_at":    self.created_at.isoformat() if self.created_at else None,
        }


class Activity(db.Model):
    __tablename__ = "activities"

    id         = db.Column(db.Integer, primary_key=True)
    lead_id    = db.Column(db.Integer, db.ForeignKey("leads.id"), nullable=False)
    actor      = db.Column(db.String(100))
    type       = db.Column(db.String(50))
    payload    = db.Column(db.Text)          # JSON string
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    lead = db.relationship("Lead", backref="activities", lazy=True)

    def to_dict(self):
        payload_parsed = {}
        if self.payload:
            try:
                payload_parsed = json.loads(self.payload)
            except (json.JSONDecodeError, TypeError):
                payload_parsed = {"raw": self.payload}

        return {
            "id":         self.id,
            "lead_id":    self.lead_id,
            "actor":      self.actor,
            "type":       self.type,
            "payload":    payload_parsed,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    key   = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(200))


# ─── Helpers ─────────────────────────────────────────────────────────────────────


def _round_robin_assign():
    """
    Round-robin agent assignment.
    Reads the last assigned agent ID from system_settings,
    picks the next one, wraps around, and persists the choice.
    """
    agents = Agent.query.order_by(Agent.id).all()
    if not agents:
        return None

    setting = SystemSetting.query.get("last_assigned_agent_id")
    last_id = int(setting.value) if setting else 0

    # Find index of last assigned agent, then pick the next one
    agent_ids = [a.id for a in agents]
    try:
        idx = agent_ids.index(last_id)
        next_idx = (idx + 1) % len(agent_ids)
    except ValueError:
        next_idx = 0

    chosen = agents[next_idx]

    # Persist
    if setting:
        setting.value = str(chosen.id)
    else:
        db.session.add(SystemSetting(key="last_assigned_agent_id", value=str(chosen.id)))

    return chosen


def _log_activity(lead_id, actor, activity_type, payload_dict):
    """Log an activity entry for a lead."""
    activity = Activity(
        lead_id=lead_id,
        actor=actor,
        type=activity_type,
        payload=json.dumps(payload_dict),
        created_at=datetime.utcnow(),
    )
    db.session.add(activity)


# ─── API Routes ──────────────────────────────────────────────────────────────────

# ── Dashboard ────────────────────────────────────────────────────────────────────


@app.route("/api/dashboard/summary", methods=["GET"])
def dashboard_summary():
    """Return aggregate stats for the dashboard."""
    leads = Lead.query.all()
    total = len(leads)

    by_stage = {}
    booked = 0
    for lead in leads:
        stage = lead.status or "New Lead"
        by_stage[stage] = by_stage.get(stage, 0) + 1
        if stage == "Booked":
            booked += 1

    today_str = date.today().isoformat()
    visits_today = Visit.query.filter(
        db.func.date(Visit.visit_start) == today_str
    ).count()

    return jsonify({
        "total_leads":  total,
        "visits_today": visits_today,
        "booked":       booked,
        "by_stage":     by_stage,
    })


# ── Leads ────────────────────────────────────────────────────────────────────────


@app.route("/api/leads", methods=["GET"])
def get_leads():
    """List all leads with optional filtering."""
    query = Lead.query

    stage = request.args.get("stage")
    if stage:
        query = query.filter_by(status=stage)

    assigned = request.args.get("assigned")
    if assigned:
        query = query.filter_by(assigned_agent_id=int(assigned))

    leads = query.order_by(Lead.created_at.desc()).all()
    return jsonify([l.to_dict() for l in leads])


@app.route("/api/leads", methods=["POST"])
def create_lead():
    """Create a new lead with auto round-robin assignment."""
    data = request.get_json()

    # Validation
    if not data:
        return jsonify({"error": "Request body is required"}), 400
    if not data.get("name"):
        return jsonify({"error": "Name is required"}), 400
    if not data.get("phone"):
        return jsonify({"error": "Phone is required"}), 400
    if not data.get("source"):
        return jsonify({"error": "Source is required"}), 400

    # Round-robin assignment
    agent = _round_robin_assign()

    lead = Lead(
        name=data["name"],
        phone=data["phone"],
        email=data.get("email"),
        source=data["source"],
        budget=data.get("budget"),
        location=data.get("location"),
        status="New Lead",
        assigned_agent_id=agent.id if agent else None,
        created_at=datetime.utcnow(),
        last_activity_at=datetime.utcnow(),
        notes=data.get("notes"),
        priority=data.get("priority"),
    )
    db.session.add(lead)
    db.session.flush()  # get lead.id before commit

    # Log auto-assignment activity
    if agent:
        _log_activity(
            lead_id=lead.id,
            actor="system",
            activity_type="assignment",
            payload_dict={"agent_id": agent.id, "note": f"Auto-assigned to {agent.name}"},
        )

    db.session.commit()
    return jsonify(lead.to_dict()), 201


@app.route("/api/leads/<int:lead_id>", methods=["GET"])
def get_lead_detail(lead_id):
    """Return full lead detail including activity timeline."""
    lead = Lead.query.get_or_404(lead_id)
    activities = (
        Activity.query
        .filter_by(lead_id=lead_id)
        .order_by(Activity.created_at.desc())
        .all()
    )

    return jsonify({
        "lead":       lead.to_dict(),
        "activities": [a.to_dict() for a in activities],
    })


@app.route("/api/leads/<int:lead_id>", methods=["PUT"])
def update_lead(lead_id):
    """General-purpose lead update."""
    lead = Lead.query.get_or_404(lead_id)
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400

    updatable_fields = [
        "name", "phone", "email", "source", "budget",
        "location", "status", "notes", "priority",
    ]
    for field in updatable_fields:
        if field in data:
            setattr(lead, field, data[field])

    lead.last_activity_at = datetime.utcnow()
    db.session.commit()
    return jsonify(lead.to_dict())


@app.route("/api/leads/<int:lead_id>/stage", methods=["PUT"])
def update_lead_stage(lead_id):
    """Move a lead to a new pipeline stage and log the activity."""
    lead = Lead.query.get_or_404(lead_id)
    data = request.get_json()

    if not data or not data.get("stage"):
        return jsonify({"error": "Stage is required"}), 400

    old_stage = lead.status
    new_stage = data["stage"]
    actor     = data.get("actor", "system")
    note      = data.get("note", f"Stage changed from {old_stage} to {new_stage}")

    lead.status = new_stage
    lead.last_activity_at = datetime.utcnow()

    _log_activity(
        lead_id=lead_id,
        actor=actor,
        activity_type="stage_change",
        payload_dict={
            "from":  old_stage,
            "to":    new_stage,
            "note":  note,
        },
    )

    db.session.commit()
    return jsonify(lead.to_dict())


@app.route("/api/leads/<int:lead_id>/assign", methods=["POST"])
def assign_lead(lead_id):
    """Manually reassign a lead to a different agent."""
    lead = Lead.query.get_or_404(lead_id)
    data = request.get_json()

    if not data or not data.get("agent_id"):
        return jsonify({"error": "agent_id is required"}), 400

    agent = Agent.query.get_or_404(data["agent_id"])

    old_agent_id = lead.assigned_agent_id
    lead.assigned_agent_id = agent.id
    lead.last_activity_at = datetime.utcnow()

    _log_activity(
        lead_id=lead_id,
        actor="system",
        activity_type="reassignment",
        payload_dict={
            "from_agent_id": old_agent_id,
            "to_agent_id":   agent.id,
            "note":          f"Reassigned to {agent.name}",
        },
    )

    db.session.commit()
    return jsonify(lead.to_dict())


# ── Visits ───────────────────────────────────────────────────────────────────────


@app.route("/api/visits", methods=["GET"])
def get_visits():
    """List visits, optionally filtered by date."""
    query = Visit.query

    date_filter = request.args.get("date")
    if date_filter:
        query = query.filter(db.func.date(Visit.visit_start) == date_filter)

    visits = query.order_by(Visit.visit_start.desc()).all()
    return jsonify([v.to_dict() for v in visits])


@app.route("/api/visits", methods=["POST"])
def create_visit():
    """Schedule a new property visit for a lead."""
    data = request.get_json()

    if not data:
        return jsonify({"error": "Request body is required"}), 400
    if not data.get("lead_id"):
        return jsonify({"error": "lead_id is required"}), 400
    if not data.get("property_name"):
        return jsonify({"error": "property_name is required"}), 400
    if not data.get("visit_start"):
        return jsonify({"error": "visit_start is required"}), 400

    # Verify lead exists
    lead = Lead.query.get_or_404(data["lead_id"])

    # Parse visit_start (ISO format from frontend DatePicker)
    try:
        visit_start = datetime.fromisoformat(
            data["visit_start"].replace("Z", "+00:00")
        )
    except (ValueError, AttributeError):
        return jsonify({"error": "Invalid visit_start format"}), 400

    visit_end = None
    if data.get("visit_end"):
        try:
            visit_end = datetime.fromisoformat(
                data["visit_end"].replace("Z", "+00:00")
            )
        except (ValueError, AttributeError):
            pass

    visit = Visit(
        lead_id=lead.id,
        agent_id=lead.assigned_agent_id,
        property_name=data["property_name"],
        visit_start=visit_start,
        visit_end=visit_end,
        outcome="Scheduled",
        notes=data.get("notes"),
        created_at=datetime.utcnow(),
    )
    db.session.add(visit)

    # Log activity
    _log_activity(
        lead_id=lead.id,
        actor="system",
        activity_type="visit_scheduled",
        payload_dict={
            "property": data["property_name"],
            "time":     data["visit_start"],
        },
    )

    # Update lead timestamps
    lead.last_activity_at = datetime.utcnow()

    db.session.commit()
    return jsonify(visit.to_dict()), 201


# ── Agents ───────────────────────────────────────────────────────────────────────


@app.route("/api/agents", methods=["GET"])
def get_agents():
    """List all agents."""
    agents = Agent.query.order_by(Agent.id).all()
    return jsonify([a.to_dict() for a in agents])


# ─── Database Initialization ─────────────────────────────────────────────────────


def _seed_agents():
    """Create default agents if the agents table is empty."""
    if Agent.query.count() == 0:
        db.session.add_all([
            Agent(name="Rahul Agent",  email="rahul@gharpayy.com",  phone="9988776655"),
            Agent(name="Sneha Agent",  email="sneha@gharpayy.com",  phone="9988776644"),
        ])
        db.session.add(SystemSetting(key="last_assigned_agent_id", value="0"))
        db.session.commit()
        print(" ✓ Seeded 2 default agents")


# ─── Entry Point ─────────────────────────────────────────────────────────────────


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        _seed_agents()
        print("\n ╔══════════════════════════════════════════╗")
        print(" ║   Gharpayy CRM Backend — Running ✓      ║")
        print(" ║   http://127.0.0.1:5000                  ║")
        print(" ╚══════════════════════════════════════════╝\n")
    app.run(debug=True)
    app.run()
