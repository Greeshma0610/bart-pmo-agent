from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from agents import beacon, scout
from agents.voice import process_freeform_speech
from database import AuditLog, Memory, Project, Request, get_db

router = APIRouter()


class HumanDecision(BaseModel):
    approver: str
    decision: str  # approve | decline | send_back


class EscalationDecision(BaseModel):
    approver: str
    escalate: bool


class VoiceCommand(BaseModel):
    text: str


@router.post("/voice/command")
def voice_command(body: VoiceCommand, db: Session = Depends(get_db)):
    return process_freeform_speech(db, body.text)


@router.get("/health")
def health():
    return {"status": "ok", "auto_approve": False}


@router.get("/requests")
def list_requests(db: Session = Depends(get_db)):
    rows = db.query(Request).order_by(Request.submitted_at.desc()).limit(50).all()
    return [
        {
            "id": r.id,
            "title": r.title,
            "division": r.division,
            "submitter": r.submitter,
            "status": r.status,
            "completeness": r.completeness,
            "owner": r.owner,
            "approval_score": r.approval_score,
            "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
        }
        for r in rows
    ]


@router.get("/requests/{request_id}")
def get_request(request_id: str, db: Session = Depends(get_db)):
    r = db.query(Request).filter(Request.id == request_id).first()
    if not r:
        raise HTTPException(404, "Request not found")
    return {
        "id": r.id,
        "title": r.title,
        "division": r.division,
        "submitter": r.submitter,
        "purpose": r.purpose,
        "funding_source": r.funding_source,
        "timeline": r.timeline,
        "why_not_existing": r.why_not_existing,
        "status": r.status,
        "completeness": r.completeness,
        "owner": r.owner,
        "approval_score": r.approval_score,
        "notes": r.notes,
    }


@router.get("/projects")
def list_projects(db: Session = Depends(get_db)):
    rows = db.query(Project).all()
    return [
        {
            "id": p.id,
            "name": p.name,
            "division": p.division,
            "owner": p.owner,
            "status": p.status,
            "source": p.source,
        }
        for p in rows
    ]


@router.get("/audit")
def audit_log(db: Session = Depends(get_db), limit: int = 100):
    rows = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": a.id,
            "agent": a.agent,
            "step": a.step,
            "action": a.action,
            "request_id": a.request_id,
            "project_id": a.project_id,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]


@router.get("/memories")
def list_memories(db: Session = Depends(get_db)):
    rows = db.query(Memory).order_by(Memory.created_at.desc()).all()
    return [
        {
            "id": m.id,
            "rule_text": m.rule_text,
            "source": m.source,
            "confidence": m.confidence,
            "applied_count": m.applied_count,
        }
        for m in rows
    ]


# --- Scout (Case 1) ---

@router.post("/scout/capture")
def scout_capture(db: Session = Depends(get_db)):
    return scout.capture_intake(db)


@router.post("/scout/parse/{request_id}")
def scout_parse(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.parse_request(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/cross-check/{request_id}")
def scout_cross_check(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.cross_check(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/chase/{request_id}")
def scout_chase(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.chase_missing(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/simulate-reply/{request_id}")
def scout_simulate_reply(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.simulate_reply(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/score/{request_id}")
def scout_score(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.score_and_prepare(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/route/{request_id}")
def scout_route(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.route_request(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/scout/approve/{request_id}")
def scout_approve(request_id: str, body: HumanDecision, db: Session = Depends(get_db)):
    try:
        return scout.human_approve(db, request_id, body.approver, body.decision)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.get("/scout/kmg-board")
def scout_kmg(db: Session = Depends(get_db)):
    return scout.prepare_kmg_board(db)


@router.post("/scout/pipeline/{request_id}")
def scout_pipeline(request_id: str, db: Session = Depends(get_db)):
    try:
        return scout.run_full_intake_pipeline(db, request_id)
    except ValueError as e:
        raise HTTPException(400, str(e))


# --- Beacon (Case 2) ---

@router.post("/beacon/collect")
def beacon_collect(db: Session = Depends(get_db)):
    return beacon.collect_status(db)


@router.post("/beacon/chase")
def beacon_chase(db: Session = Depends(get_db)):
    return beacon.chase_directors(db)


@router.post("/beacon/simulate-replies")
def beacon_replies(db: Session = Depends(get_db)):
    return beacon.simulate_director_replies(db)


@router.get("/beacon/escalation")
def beacon_escalation(db: Session = Depends(get_db)):
    return beacon.prepare_escalation(db)


@router.post("/beacon/escalate")
def beacon_escalate(body: EscalationDecision, db: Session = Depends(get_db)):
    return beacon.human_escalate(db, body.approver, body.escalate)


@router.get("/beacon/status-pack")
def beacon_status_pack(db: Session = Depends(get_db)):
    return beacon.generate_status_pack(db)


@router.post("/beacon/overnight")
def beacon_overnight(db: Session = Depends(get_db)):
    return beacon.run_overnight_collection(db)
