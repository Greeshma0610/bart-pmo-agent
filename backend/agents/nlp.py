"""
Natural language understanding — say anything, agents figure out what to do.
Uses keyword scoring + intent patterns (no API key required).
"""

import re
from typing import Any, Dict, List, Tuple

# Each intent: keywords with weights. Higher = stronger match.
INTENTS: List[Dict[str, Any]] = [
  {
    "action": "run_scenario", "params": {"scenario": 1},
    "keywords": {
      "intake": 3, "wake": 3, "unwatched": 4, "backlog": 3, "unseen": 3,
      "capture": 2, "incoming": 2, "sharepoint": 3, "form": 2, "requests": 2,
      "start": 1, "begin": 1, "check": 1, "find": 2, "pile": 2, "sitting": 2,
    },
    "phrases": ["wake the intake", "check intake", "scenario 1", "scenario one", "process intake", "handle intake"],
    "iris": "I'll wake the intake — capture, parse, cross-check, and route.",
  },
  {
    "action": "run_scenario", "params": {"scenario": 2},
    "keywords": {
      "chase": 3, "missing": 3, "incomplete": 3, "email": 2, "fields": 2,
      "details": 2, "submitter": 2, "reply": 2, "follow": 2, "half": 2,
    },
    "phrases": ["chase missing", "missing details", "scenario 2", "email submitter", "get missing info"],
    "iris": "I'll chase the missing details and email the submitter.",
  },
  {
    "action": "run_scenario", "params": {"scenario": 3},
    "keywords": {
      "score": 4, "likelihood": 3, "percent": 2, "approve": 2, "approval": 2,
      "never": 2, "auto": 2, "human": 2, "decide": 2,
    },
    "phrases": ["score request", "score never approve", "scenario 3", "calculate score"],
    "iris": "I'll score the request but won't auto-approve — that's your call.",
  },
  {
    "action": "run_scenario", "params": {"scenario": 4},
    "keywords": {
      "kmg": 5, "round": 3, "table": 3, "meeting": 3, "board": 3, "governance": 3,
      "thursday": 2, "deck": 2, "decide": 1,
    },
    "phrases": ["kmg round table", "prepare meeting", "scenario 4", "governance board"],
    "iris": "I'll prepare the KMG round table board.",
  },
  {
    "action": "run_scenario", "params": {"scenario": 5},
    "keywords": {
      "status": 3, "overnight": 4, "beacon": 4, "collect": 3, "project": 2,
      "jira": 2, "excel": 2, "directors": 2, "chasing": 3, "report": 2,
      "weekly": 2, "morning": 2,
    },
    "phrases": ["collect status", "status without chasing", "scenario 5", "overnight collection", "project status"],
    "iris": "Beacon will collect status overnight — no human chasing needed.",
  },
  {
    "action": "run_scenario", "params": {"scenario": 6},
    "keywords": {
      "memory": 4, "remember": 3, "recall": 3, "learned": 3, "correction": 3,
      "past": 2, "history": 2, "pattern": 2,
    },
    "phrases": ["memory in action", "scenario 6", "show memory", "what do you remember"],
    "iris": "I'll show what the agents remember from past corrections.",
  },
  {
    "action": "human_approve", "params": {"decision": "approve"},
    "keywords": {
      "approve": 5, "approved": 5, "yes": 2, "accept": 3, "proceed": 3,
      "go": 2, "ahead": 2, "send": 2, "round": 1, "table": 1, "ok": 2, "okay": 2,
      "good": 2, "fine": 2, "do": 1, "it": 1,
    },
    "phrases": ["approve it", "yes approve", "go ahead", "send to round table", "looks good"],
    "iris": "Approved. Logged against the request.",
  },
  {
    "action": "human_approve", "params": {"decision": "decline"},
    "keywords": {
      "decline": 5, "reject": 5, "deny": 5, "no": 3, "refuse": 4, "turn": 2, "down": 2,
    },
    "phrases": ["decline it", "reject request", "say no", "turn it down"],
    "iris": "Declined. Submitter will get the reason in writing.",
  },
  {
    "action": "human_escalate", "params": {"escalate": True},
    "keywords": {
      "escalate": 5, "vp": 3, "silent": 3, "copy": 2, "owners": 2, "urgent": 2,
    },
    "phrases": ["escalate both", "escalate to vp", "copy the owners"],
    "iris": "Escalated. Owners copied.",
  },
  {
    "action": "human_escalate", "params": {"escalate": False},
    "keywords": {"leave": 3, "stale": 3, "wait": 2, "later": 2},
    "phrases": ["leave it", "don't escalate", "do not escalate", "wait"],
    "iris": "Left marked stale on the dashboard.",
  },
  {
    "action": "scout_capture", "params": {},
    "keywords": {"capture": 3, "find": 2, "count": 2, "how": 1, "many": 2},
    "phrases": ["how many requests", "count requests", "capture intake"],
    "iris": "Scanning intake now.",
  },
  {
    "action": "scout_route", "params": {},
    "keywords": {"route": 4, "assign": 3, "owner": 3, "send": 2, "forward": 2},
    "phrases": ["route request", "assign owner", "send to owner"],
    "iris": "Routing to the right owner.",
  },
  {
    "action": "scout_chase", "params": {},
    "keywords": {"chase": 3, "email": 2, "remind": 2, "ask": 2, "missing": 2},
    "phrases": ["send email", "chase submitter", "ask for details"],
    "iris": "Drafting the chase email.",
  },
  {
    "action": "scout_cross_check", "params": {},
    "keywords": {"cross": 3, "check": 2, "tools": 3, "existing": 3, "duplicate": 3, "power": 2, "bi": 2},
    "phrases": ["cross check tools", "check existing tools", "any duplicate"],
    "iris": "Checking against district tools.",
  },
  {
    "action": "scout_score", "params": {},
    "keywords": {"score": 4, "likelihood": 3, "chance": 2, "probability": 2},
    "phrases": ["what's the score", "how likely", "score this"],
    "iris": "Calculating approval likelihood.",
  },
  {
    "action": "beacon_overnight", "params": {},
    "keywords": {"beacon": 3, "overnight": 3, "status": 2, "collect": 2, "projects": 2},
    "phrases": ["run beacon", "overnight status", "status pack"],
    "iris": "Running overnight status collection.",
  },
  {
    "action": "show_tab", "params": {"tab": "requests"},
    "keywords": {"requests": 3, "intake": 2, "list": 2, "show": 1},
    "phrases": ["show requests", "list requests", "open requests"],
    "iris": "Here are the requests.",
  },
  {
    "action": "show_tab", "params": {"tab": "projects"},
    "keywords": {"projects": 3, "show": 1},
    "phrases": ["show projects", "list projects"],
    "iris": "Here are the projects.",
  },
  {
    "action": "show_tab", "params": {"tab": "audit"},
    "keywords": {"audit": 4, "log": 2, "history": 2, "actions": 2},
    "phrases": ["show audit", "audit log", "what happened"],
    "iris": "Here's the audit log.",
  },
  {
    "action": "show_tab", "params": {"tab": "memory"},
    "keywords": {"memory": 3, "memories": 3, "rules": 2, "learned": 2},
    "phrases": ["show memory", "what do you remember"],
    "iris": "Here's what the agents remember.",
  },
  {
    "action": "help", "params": {},
    "keywords": {"help": 5, "what": 2, "can": 2, "do": 2, "commands": 3, "how": 2},
    "phrases": ["help", "what can you do", "how does this work"],
    "iris": "Just tell me what you need — intake, status, approve, escalate, anything.",
  },
  {
    "action": "do_everything", "params": {},
    "keywords": {
      "everything": 5, "all": 4, "full": 3, "complete": 3, "whole": 3, "entire": 3,
      "work": 2, "job": 2, "process": 2, "handle": 2, "take": 2, "care": 2,
    },
    "phrases": [
      "do everything", "do all the work", "handle everything", "take care of it",
      "do the full process", "run everything", "just do it", "do your job",
    ],
    "iris": "I'll run the full intake pipeline — capture through route. You only approve at the end.",
  },
]

# Map spoken numbers to scenario
NUMBER_WORDS = {
  "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
  "1": 1, "2": 2, "3": 3, "4": 4, "5": 5, "6": 6,
}


def _normalize(text: str) -> str:
    t = text.lower().strip()
    t = re.sub(r"[^\w\s'-]", " ", t)
    return " ".join(t.split())


def _tokens(text: str) -> List[str]:
    return _normalize(text).split()


def _score_intent(text: str, intent: Dict[str, Any]) -> float:
    t = _normalize(text)
    tokens = set(_tokens(text))
    score = 0.0

    for phrase in intent.get("phrases", []):
        if phrase in t:
            score += 10.0

    for kw, weight in intent.get("keywords", {}).items():
        if kw in tokens or kw in t:
            score += weight

    return score


def understand_anything(text: str) -> Dict[str, Any]:
    """
    Understand free-form speech and return the best action plan.
  Can return multiple steps for compound requests.
    """
    t = _normalize(text)
    if not t:
        return {"actions": [], "iris_says": "I didn't hear anything. Try again.", "confidence": 0}

    # Scenario number override: "scenario 3", "run 2"
    for word, num in NUMBER_WORDS.items():
        if f"scenario {word}" in t or f"run {word}" in t or f"number {word}" in t:
            return {
                "actions": [{"action": "run_scenario", "params": {"scenario": num}}],
                "iris_says": f"Running scenario {num}.",
                "confidence": 0.95,
                "heard": text,
            }

    # Score all intents
    scored = []
    for intent in INTENTS:
        s = _score_intent(text, intent)
        if s > 0:
            scored.append((s, intent))

    scored.sort(key=lambda x: x[0], reverse=True)

    if not scored or scored[0][0] < 2:
        # Smart fallback: try to infer from any PMO-related words
        return _smart_fallback(text)

    best_score, best = scored[0]
    confidence = min(0.99, best_score / 15.0)

    actions = [{"action": best["action"], "params": dict(best.get("params", {}))}]

    # Compound: "capture and route" → multiple steps
    if " and " in t or " then " in t:
        extra = _extract_compound_actions(t)
        for e in extra:
            if e not in [a["action"] for a in actions]:
                actions.append({"action": e, "params": {}})

    return {
        "actions": actions,
        "iris_says": best.get("iris", "On it."),
        "confidence": round(confidence, 2),
        "heard": text,
        "matched_intent": best["action"],
    }


def _extract_compound_actions(text: str) -> List[str]:
    t = _normalize(text)
    found = []
    checks = [
        ("capture", "scout_capture"), ("parse", "scout_parse"), ("check", "scout_cross_check"),
        ("route", "scout_route"), ("chase", "scout_chase"), ("score", "scout_score"),
        ("approve", "human_approve"), ("escalate", "human_escalate"),
        ("status", "beacon_overnight"), ("collect", "beacon_overnight"),
    ]
    for kw, action in checks:
        if kw in t and action not in found:
            found.append(action)
    return found


def _smart_fallback(text: str) -> Dict[str, Any]:
    """When nothing matches well — guess the most helpful action."""
    t = _normalize(text)
    tokens = set(_tokens(text))

    # Greeting / vague
    if any(w in tokens for w in ("hello", "hi", "hey", "start", "begin")):
        return {
            "actions": [{"action": "run_scenario", "params": {"scenario": 1}}],
            "iris_says": "Hello. I'll start by waking the intake — that's usually where the backlog is.",
            "confidence": 0.5,
            "heard": text,
        }

    # Question about requests/projects
    if any(w in t for w in ("how many", "count", "number of")):
        return {
            "actions": [{"action": "scout_capture", "params": {}}],
            "iris_says": "Let me count what's in the intake.",
            "confidence": 0.5,
            "heard": text,
        }

    # Anything with "request" → parse + check + route pipeline
    if "request" in t or "ticket" in t or "submission" in t:
        return {
            "actions": [
                {"action": "scout_parse", "params": {}},
                {"action": "scout_cross_check", "params": {}},
                {"action": "scout_route", "params": {}},
            ],
            "iris_says": "I'll read the request, check existing tools, and route it.",
            "confidence": 0.45,
            "heard": text,
        }

    # Anything with "project" → beacon
    if "project" in t or "director" in t or "update" in t:
        return {
            "actions": [{"action": "beacon_overnight", "params": {}}],
            "iris_says": "Sounds like a status question. I'll run Beacon's collection.",
            "confidence": 0.45,
            "heard": text,
        }

    # Default: run full intake scenario — "do something useful"
    return {
        "actions": [{"action": "run_scenario", "params": {"scenario": 1}}],
        "iris_says": (
            "I'm not sure exactly what you meant, so I'll wake the intake and process "
            "the backlog. Say help anytime for more options."
        ),
        "confidence": 0.3,
        "heard": text,
    }
