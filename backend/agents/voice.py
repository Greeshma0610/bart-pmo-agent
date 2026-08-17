"""Voice command router — say anything, agents do the work."""

from typing import Any, Dict, List

from sqlalchemy.orm import Session

from agents import beacon, scout
from agents.nlp import understand_anything

DEFAULT_REQUEST = "REQ-2026-0412"


def _exec_one(db: Session, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    request_id = params.get("request_id", DEFAULT_REQUEST)
    approver = params.get("approver", "Voice user")

    if action == "run_scenario":
        n = params.get("scenario", 1)
        titles = {
            1: "Wake the intake", 2: "Chase missing details", 3: "Score never approve",
            4: "KMG round table", 5: "Status without chasing", 6: "Memory in action",
        }
        return {
            "action": action, "scenario": n, "title": titles.get(n, ""),
            "auto_run": True, "step_summary": f"Running scenario {n}",
        }

    if action == "do_everything":
        return {
            "action": "run_pipeline", "auto_run": True,
            "step_summary": "Full intake pipeline",
        }

    if action == "scout_capture":
        r = scout.capture_intake(db)
        return {"action": action, "result": r, "step_summary": f"Captured {r['count']} requests"}

    if action == "scout_parse":
        r = scout.parse_request(db, request_id)
        return {"action": action, "result": r, "step_summary": f"Parsed — {r['completeness']}% complete"}

    if action == "scout_cross_check":
        r = scout.cross_check(db, request_id)
        return {"action": action, "result": r, "step_summary": "Cross-checked district tools"}

    if action == "scout_chase":
        r = scout.chase_missing(db, request_id)
        return {"action": action, "result": r, "step_summary": "Chase email sent" if r.get("email_sent") else "No missing fields"}

    if action == "scout_route":
        r = scout.route_request(db, request_id)
        return {"action": action, "result": r, "step_summary": f"Routed to {r['owner']}"}

    if action == "scout_score":
        r = scout.score_and_prepare(db, request_id)
        return {"action": action, "result": r, "step_summary": f"Score: {r['approval_score']}% — waiting for human"}

    if action == "human_approve":
        decision = params.get("decision", "approve")
        r = scout.human_approve(db, request_id, approver, decision)
        return {"action": action, "result": r, "step_summary": f"{decision} by {approver}"}

    if action == "human_escalate":
        esc = params.get("escalate", True)
        r = beacon.human_escalate(db, approver, esc)
        return {"action": action, "result": r, "step_summary": "Escalated" if esc else "Left stale"}

    if action == "beacon_overnight":
        overnight = beacon.run_overnight_collection(db)
        pack = beacon.generate_status_pack(db)
        return {
            "action": action,
            "result": {"overnight": overnight, "status_pack": pack},
            "step_summary": f"{pack['total_projects']} projects — status pack ready",
        }

    if action == "show_tab":
        return {"action": action, "tab": params.get("tab", "thread"), "step_summary": f"Show {params.get('tab')}"}

    if action == "help":
        return {
            "action": action,
            "commands": [
                "Just speak naturally — 'check the intake', 'approve it', 'collect project status'",
                "Or say 'do everything' for the full pipeline",
            ],
            "step_summary": "Help",
        }

    return {"action": "unknown", "step_summary": "Unknown action"}


def process_freeform_speech(db: Session, text: str) -> Dict[str, Any]:
    """Main entry: understand anything, execute all matched actions."""
    plan = understand_anything(text)
    steps_done: List[Dict[str, Any]] = []
    auto_run = False
    scenario = None
    tab = None

    for item in plan.get("actions", []):
        result = _exec_one(db, item["action"], item.get("params", {}))
        steps_done.append(result)
        if result.get("auto_run"):
            auto_run = True
            scenario = result.get("scenario")
        if result.get("tab"):
            tab = result.get("tab")

    # Build Iris response from what actually happened
    summaries = [s.get("step_summary", "") for s in steps_done if s.get("step_summary")]
    if summaries:
        iris_followup = " Done. ".join(summaries) + "."
    else:
        iris_followup = plan.get("iris_says", "Done.")

    return {
        "heard": text,
        "confidence": plan.get("confidence", 0),
        "iris_says": plan.get("iris_says", "") + " " + iris_followup,
        "steps": steps_done,
        "auto_run": auto_run,
        "scenario": scenario,
        "tab": tab,
        "action": plan.get("matched_intent", steps_done[0]["action"] if steps_done else "unknown"),
    }


# Keep backward-compatible single-command API
def parse_voice_command(text: str):
    plan = understand_anything(text)
    if plan.get("actions"):
        a = plan["actions"][0]
        return a["action"], a.get("params", {})
    return "unknown", {"heard": text}


def execute_voice_command(db: Session, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
    return process_freeform_speech(db, params.get("heard", ""))
