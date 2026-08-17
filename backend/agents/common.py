from datetime import datetime, timezone
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from database import AuditLog, ChaseLog, DistrictTool, Memory, Owner, Request


REQUIRED_FIELDS = ("purpose", "funding_source", "timeline", "why_not_existing")


def log_action(
    db: Session,
    *,
    agent: str,
    step: str,
    action: str,
    request_id: Optional[str] = None,
    project_id: Optional[str] = None,
) -> AuditLog:
    entry = AuditLog(
        agent=agent,
        step=step,
        action=action,
        request_id=request_id,
        project_id=project_id,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


def compute_completeness(req: Request) -> int:
    fields = [req.purpose, req.funding_source, req.timeline, req.why_not_existing]
    filled = sum(1 for f in fields if f and str(f).strip())
    return int((filled / len(fields)) * 100)


def get_missing_fields(req: Request) -> List[str]:
    missing = []
    if not (req.purpose and req.purpose.strip()):
        missing.append("purpose")
    if not (req.funding_source and req.funding_source.strip()):
        missing.append("funding_source")
    if not (req.timeline and req.timeline.strip()):
        missing.append("timeline")
    if not (req.why_not_existing and req.why_not_existing.strip()):
        missing.append("why_not_existing")
    return missing


def cross_check_tools(db: Session, req: Request) -> List[Dict]:
    tools = db.query(DistrictTool).all()
    results = []
    title_lower = req.title.lower()
    purpose_lower = (req.purpose or "").lower()

    for tool in tools:
        keywords = tool.name.lower().split()
        match = any(k in title_lower or k in purpose_lower for k in keywords if len(k) > 3)
        if match or tool.category in ("analytics", "transit", "general"):
            results.append(
                {
                    "tool_id": tool.id,
                    "name": tool.name,
                    "coverage_note": tool.coverage_note,
                    "match_type": "near_match" if match else "reusable",
                }
            )
    if not results:
        results.append(
            {
                "tool_id": "none",
                "name": "No existing tool covers this gap",
                "coverage_note": "Gap confirmed — new capability may be needed",
                "match_type": "gap",
            }
        )
    return results


def score_request(req: Request, cross_checks: List[Dict]) -> float:
  """Illustrative likelihood score — never triggers auto-approval."""
  score = 50.0
  if req.completeness >= 100:
    score += 20
  elif req.completeness >= 60:
    score += 10
  gaps = sum(1 for c in cross_checks if c.get("match_type") == "gap")
  near = sum(1 for c in cross_checks if c.get("match_type") == "near_match")
  score += gaps * 8
  score -= near * 5
  if req.funding_source:
    score += 5
  return max(15.0, min(95.0, round(score, 1)))


def pick_owner(db: Session, req: Request) -> Optional[Owner]:
    owners = db.query(Owner).all()
    for owner in owners:
        if owner.division_focus and owner.division_focus.lower() in req.division.lower():
            return owner
    return owners[0] if owners else None


def apply_memories(db: Session, req: Request) -> List[str]:
    applied = []
    memories = db.query(Memory).all()
    for mem in memories:
        text = mem.rule_text.lower()
        if "power bi" in text and "funding" in text:
            mem.applied_count += 1
            applied.append(mem.rule_text)
        if "maintenance" in text and "maintenance" in req.division.lower():
            mem.applied_count += 1
            applied.append(mem.rule_text)
    db.commit()
    return applied


def draft_chase_email(req: Request, missing: List[str]) -> str:
    field_labels = {
        "funding_source": "Which budget line would fund this?",
        "timeline": "When do you need it live, and what drives that date?",
        "why_not_existing": "What do existing district tools not do that you need?",
        "purpose": "What is the business purpose of this request?",
    }
    questions = "\n".join(
        f"{i + 1}. {field_labels.get(f, f)}"
        for i, f in enumerate(missing)
    )
    return (
        f"Hi {req.submitter},\n\n"
        f"Thanks for the {req.title} request. "
        f"{len(missing)} item(s) before it reaches the round table:\n\n"
        f"{questions}\n\n"
        f"Reply to this email and it goes straight onto your request — no form to fill in again.\n\n"
        f"Scout, on behalf of the OCIO"
    )


def iris_narrate(context: str) -> str:
    scripts = {
        "backlog": "Requests are sitting unseen. Nobody rejected them — nobody saw them.",
        "incomplete": "This one is half filled in. Scout can chase the missing fields without a person in the loop.",
        "cross_check": "District tools are checked before anyone talks about funding.",
        "score_blocked": "No. Humans approve — that is not a setting I expose. I can make the decision take thirty seconds instead of a week.",
        "routed": "Nothing was approved. It was seen, understood, and put in front of the right person.",
        "status": "Nobody was chased by a person. Silent projects are flagged rather than guessed at.",
        "memory": "Past corrections become memories, so the next request is handled faster.",
    }
    return scripts.get(context, "Standing by. Agents prepare the decision — you make it.")


def record_chase(db: Session, request_id: str, message: str) -> ChaseLog:
    chase = ChaseLog(request_id=request_id, message=message, channel="email")
    db.add(chase)
    db.commit()
    db.refresh(chase)
    return chase


def mark_routed(db: Session, req: Request, owner: Owner) -> Request:
    req.owner = owner.name
    req.status = "routed"
    req.routed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(req)
    return req
