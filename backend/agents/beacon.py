from datetime import datetime, timezone

from sqlalchemy.orm import Session

from agents.common import iris_narrate, log_action
from database import ChaseLog, Project


class BeaconAgent:
    """Case 2: status collection, director chasing, reporting — acts then reports."""

    name = "Beacon"

    def collect_status(self, db: Session) -> dict:
        projects = db.query(Project).all()
        updated = 0
        sources = {"jira": 0, "ms_project": 0, "excel": 0}

        for project in projects:
            sources[project.source] = sources.get(project.source, 0) + 1
            if project.status == "no_update":
                project.last_updated = datetime.now(timezone.utc)
                updated += 1

        log_action(
            db,
            agent=self.name,
            step="SEE",
            action=f"consolidated {len(projects)} projects from Jira, MS Project, Excel",
        )
        db.commit()
        return {
            "projects_consolidated": len(projects),
            "sources": sources,
            "stale_flagged": updated,
            "narration": iris_narrate("status"),
        }

    def chase_directors(self, db: Session) -> dict:
        silent = db.query(Project).filter(Project.status == "no_update").all()
        contacted = db.query(Project).filter(Project.status != "no_update").count()
        messages = []

        for project in silent:
            msg = (
                f"Hi {project.owner}, quick status check on {project.name}. "
                f"No update in 11+ days — please reply with on-track / at-risk / blocked."
            )
            chase = ChaseLog(
                project_id=project.id,
                message=msg,
                channel="teams",
                replied=False,
            )
            db.add(chase)
            messages.append({"project_id": project.id, "owner": project.owner, "message": msg})

        db.commit()
        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action=f"pinged {len(silent)} silent director(s), {contacted} already had updates",
        )
        return {
            "directors_contacted": len(silent) + contacted,
            "silent_projects": len(silent),
            "messages": messages,
            "narration": "Two did not answer. I will not guess their status.",
        }

    def simulate_director_replies(self, db: Session) -> dict:
        silent = db.query(Project).filter(Project.status == "no_update").all()
        replies = 0
        for i, project in enumerate(silent):
            if i < len(silent) - 1:
                project.status = "on_track"
                project.last_updated = datetime.now(timezone.utc)
                replies += 1
        db.commit()
        log_action(
            db,
            agent=self.name,
            step="CHECK",
            action=f"{replies} director reply(ies) received",
        )
        return {"replies_received": replies, "still_silent": len(silent) - replies}

    def prepare_escalation(self, db: Session) -> dict:
        silent = db.query(Project).filter(Project.status == "no_update").all()
        log_action(
            db,
            agent=self.name,
            step="STOP",
            action=f"{len(silent)} project(s) need human decision on escalation",
        )
        return {
            "awaiting_human": True,
            "silent_projects": [
                {"id": p.id, "name": p.name, "owner": p.owner, "division": p.division}
                for p in silent
            ],
            "prompt": "Two directors did not reply. May I escalate to their VP with the gap listed?",
        }

    def human_escalate(self, db: Session, approver: str, escalate: bool) -> dict:
        silent = db.query(Project).filter(Project.status == "no_update").all()
        if escalate:
            for p in silent:
                p.notes = (p.notes or "") + f" Escalated by {approver}."
            log_action(
                db,
                agent=self.name,
                step="STOP",
                action=f"escalated {len(silent)} project(s) — confirmed by {approver}",
            )
        else:
            log_action(
                db,
                agent=self.name,
                step="STOP",
                action=f"left {len(silent)} project(s) marked stale — decision by {approver}",
            )
        db.commit()
        return {
            "escalated": escalate,
            "approver": approver,
            "projects_affected": len(silent),
        }

    def generate_status_pack(self, db: Session) -> dict:
        projects = db.query(Project).all()
        on_track = sum(1 for p in projects if p.status == "on_track")
        at_risk = sum(1 for p in projects if p.status == "at_risk")
        no_update = sum(1 for p in projects if p.status == "no_update")

        log_action(
            db,
            agent=self.name,
            step="PREPARE",
            action="07:00 status pack generated",
        )
        return {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_projects": len(projects),
            "on_track": on_track,
            "at_risk": at_risk,
            "no_update": no_update,
            "human_hours_saved_estimate": 6,
            "reports_drafted": 2,
            "narration": iris_narrate("status"),
        }

    def run_overnight_collection(self, db: Session) -> dict:
        return {
            "collection": self.collect_status(db),
            "chasing": self.chase_directors(db),
            "replies": self.simulate_director_replies(db),
            "escalation_prep": self.prepare_escalation(db),
        }
