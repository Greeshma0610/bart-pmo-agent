from sqlalchemy.orm import Session

from agents.common import (
    apply_memories,
    compute_completeness,
    cross_check_tools,
    draft_chase_email,
    get_missing_fields,
    iris_narrate,
    log_action,
    mark_routed,
    pick_owner,
    record_chase,
    score_request,
)
from config import AUTO_APPROVE_ENABLED
from database import Memory, Request


class ScoutAgent:
    """Case 1: intake, parse, cross-check, route — prepares, never approves."""

    name = "Scout"

    def capture_intake(self, db: Session) -> dict:
        unseen = db.query(Request).filter(Request.status.in_(["new", "incomplete"])).all()
        log_action(
            db,
            agent=self.name,
            step="SEE",
            action=f"{len(unseen)} unseen requests captured and grouped by division",
        )
        return {
            "count": len(unseen),
            "requests": [
                {
                    "id": r.id,
                    "title": r.title,
                    "division": r.division,
                    "submitter": r.submitter,
                    "status": r.status,
                    "completeness": r.completeness,
                }
                for r in unseen
            ],
            "narration": iris_narrate("backlog"),
        }

    def parse_request(self, db: Session, request_id: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        req.completeness = compute_completeness(req)
        missing = get_missing_fields(req)
        if missing:
            req.status = "incomplete"
        db.commit()

        log_action(
            db,
            agent=self.name,
            step="SEE",
            action=f"parsed {request_id} — {req.completeness}% complete",
            request_id=request_id,
        )
        return {
            "request_id": request_id,
            "completeness": req.completeness,
            "missing_fields": missing,
            "parsed_fields": {
                "purpose": bool(req.purpose),
                "division": req.division,
                "funding_source": bool(req.funding_source),
                "timeline": bool(req.timeline),
                "why_not_existing": bool(req.why_not_existing),
            },
            "narration": iris_narrate("incomplete") if missing else iris_narrate("routed"),
        }

    def cross_check(self, db: Session, request_id: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        checks = cross_check_tools(db, req)
        apply_memories(db, req)
        log_action(
            db,
            agent=self.name,
            step="CHECK",
            action=f"cross-checked {request_id} against {len(checks)} district tool(s)",
            request_id=request_id,
        )
        return {
            "request_id": request_id,
            "cross_checks": checks,
            "narration": iris_narrate("cross_check"),
        }

    def chase_missing(self, db: Session, request_id: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        missing = get_missing_fields(req)
        if not missing:
            return {"request_id": request_id, "message": "No missing fields", "email_sent": False}

        email = draft_chase_email(req, missing)
        record_chase(db, request_id, email)
        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"chase email drafted for {len(missing)} missing field(s)",
            request_id=request_id,
        )
        return {"request_id": request_id, "email": email, "email_sent": True, "missing_fields": missing}

    def simulate_reply(self, db: Session, request_id: str) -> dict:
        """Demo helper: simulate submitter replying with missing info."""
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        if not req.funding_source:
            req.funding_source = "Operations capital line 4.2"
        if not req.timeline:
            req.timeline = "Q1 2027 — driven by fleet refresh schedule"
        if not req.why_not_existing:
            req.why_not_existing = "Ops Insight covers dashboards but not bridging logic during outages"
        req.completeness = compute_completeness(req)
        req.status = "awaiting_approval"
        db.commit()

        mem = Memory(
            rule_text="Maintenance requests almost always omit the funding line — ask for it in the first email.",
            source="From exchange today",
            confidence="new",
        )
        db.add(mem)
        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"reply parsed — request {request_id} now complete",
            request_id=request_id,
        )
        db.commit()
        return {"request_id": request_id, "completeness": req.completeness, "status": req.status}

    def score_and_prepare(self, db: Session, request_id: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        checks = cross_check_tools(db, req)
        score = score_request(req, checks)
        req.approval_score = score
        db.commit()

        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"likelihood {score}% from comparable past requests",
            request_id=request_id,
        )
        log_action(
            db,
            agent=self.name,
            step="STOP",
            action="auto-approval disabled by design — human decision required",
            request_id=request_id,
        )
        return {
            "request_id": request_id,
            "approval_score": score,
            "auto_approve_blocked": not AUTO_APPROVE_ENABLED,
            "cross_checks": checks,
            "awaiting_human": True,
            "narration": iris_narrate("score_blocked"),
        }

    def route_request(self, db: Session, request_id: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        owner = pick_owner(db, req)
        if not owner:
            raise ValueError("No owners configured")

        mark_routed(db, req, owner)
        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"routed to {owner.name} · {owner.team}",
            request_id=request_id,
        )
        return {
            "request_id": request_id,
            "owner": owner.name,
            "team": owner.team,
            "submitter_notified": True,
            "narration": iris_narrate("routed"),
        }

    def human_approve(self, db: Session, request_id: str, approver: str, decision: str) -> dict:
        req = db.query(Request).filter(Request.id == request_id).first()
        if not req:
            raise ValueError(f"Request {request_id} not found")

        if decision not in ("approve", "decline", "send_back"):
            raise ValueError("decision must be approve, decline, or send_back")

        req.status = {"approve": "approved", "decline": "declined", "send_back": "incomplete"}[decision]
        db.commit()

        log_action(
            db,
            agent=self.name,
            step="STOP",
            action=f"{decision}d by {approver} — logged against request",
            request_id=request_id,
        )
        return {
            "request_id": request_id,
            "decision": decision,
            "approver": approver,
            "status": req.status,
            "auto_approved": False,
        }

    def prepare_kmg_board(self, db: Session) -> dict:
        requests = db.query(Request).all()
        ready = []
        awaiting = []
        duplicates = []

        for req in requests:
            if req.status == "awaiting_approval" or (req.completeness >= 80 and req.owner):
                ready.append(req)
            elif req.status == "incomplete":
                awaiting.append(req)
            elif "photo" in req.title.lower() or "duplicate" in (req.notes or "").lower():
                duplicates.append(req)
            elif req.status in ("new", "routed"):
                ready.append(req)

        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"KMG board: {len(ready)} ready, {len(awaiting)} awaiting info, {len(duplicates)} duplicate(s)",
        )
        return {
            "ready": [{"id": r.id, "title": r.title, "score": r.approval_score} for r in ready],
            "awaiting_info": [{"id": r.id, "title": r.title} for r in awaiting],
            "duplicates": [{"id": r.id, "title": r.title} for r in duplicates],
        }

    def run_full_intake_pipeline(self, db: Session, request_id: str) -> dict:
        """End-to-end Case 1 pipeline for a single request."""
        steps = []
        steps.append(self.capture_intake(db))
        steps.append(self.parse_request(db, request_id))
        steps.append(self.cross_check(db, request_id))

        req = db.query(Request).filter(Request.id == request_id).first()
        if req and get_missing_fields(req):
            steps.append(self.chase_missing(db, request_id))
        else:
            steps.append(self.route_request(db, request_id))
            if req and req.completeness >= 60:
                steps.append(self.score_and_prepare(db, request_id))

        return {"request_id": request_id, "pipeline": steps}
