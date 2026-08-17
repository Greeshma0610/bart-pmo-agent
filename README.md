# BART OCIO · AI PMO Agents

AI agents that automate PMO **preparation** work for BART's Office of the Chief Information Officer.  
**Agents prepare the decision. People make it.**

## Problem

- SharePoint intake form has been **unwatched for 3 years** — 41+ requests piled up
- Incomplete requests cause **weeks of email back-and-forth**
- Project status scattered across **Jira, MS Project, Excel** — PMO chases directors manually
- **No auto-approval** — humans always decide; agents only prepare

## Agents

| Agent | Case | Role |
|-------|------|------|
| **Scout** | Case 1 | Intake, parse, cross-check, route, score, chase missing fields |
| **Beacon** | Case 2 | Overnight status collection, director chasing, status packs |
| **Iris** | — | Concierge — explains findings, asks for human permission |
| **Rook** | — | Operator — drives the UI (demo layer) |

## Audit trail (every action logged)

1. **SEE** — Capture intake / status sources  
2. **CHECK** — Cross-reference against district tools  
3. **PREPARE** — Score, route, draft emails, build KMG board  
4. **STOP** — Hand to human for approve / reject / escalate  

## Quick start

```bash
cd bart-pmo-agent/backend
pip install -r requirements.txt
python main.py
```

Open **http://localhost:8000** in your browser.

## Deploy on Render (free)

This repo includes `render.yaml` (free plan). API + frontend deploy as one web service.

### A. Put the code on GitHub (once)

In PowerShell from this folder:

```powershell
cd C:\Users\Greeshma\Downloads\bart-pmo-agent
& "$env:ProgramFiles\GitHub CLI\gh.exe" auth login
& "$env:ProgramFiles\GitHub CLI\gh.exe" repo create bart-pmo-agent --public --source=. --remote=origin --push
```

Follow the browser prompts for `auth login`, then the repo URL will print.

### B. Deploy on Render

1. Open [https://dashboard.render.com](https://dashboard.render.com) and sign in (GitHub login is fine).
2. **New → Blueprint**.
3. Connect the `bart-pmo-agent` repository.
4. Apply the blueprint (`render.yaml`) and wait until the service is **Live**.
5. Open the service URL, e.g. `https://bart-pmo-agent.onrender.com/`  
   Ask-driven demo: type a question in the Ask box.  
   Hands-free: add `?present=1`.

**Notes**
- Free instances sleep after idle; the first open after sleep can take ~30–60 seconds.
- Free SQLite data may reset when Render restarts the service (fine for the demo).
- For persistent data later, upgrade to a paid plan and mount a disk at `/var/data` with `DATA_DIR=/var/data`.

## API endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/requests` | List intake requests |
| POST | `/api/scout/capture` | Capture unseen intake |
| POST | `/api/scout/parse/{id}` | Parse a request |
| POST | `/api/scout/cross-check/{id}` | Cross-check district tools |
| POST | `/api/scout/chase/{id}` | Draft chase email for missing fields |
| POST | `/api/scout/route/{id}` | Route to owner |
| POST | `/api/scout/score/{id}` | Score (never auto-approves) |
| POST | `/api/scout/approve/{id}` | Human approve/decline |
| GET | `/api/scout/kmg-board` | Prepare KMG round table board |
| POST | `/api/beacon/overnight` | Run overnight status collection |
| GET | `/api/beacon/status-pack` | Generate 07:00 status pack |
| GET | `/api/audit` | Full audit log |
| GET | `/api/memories` | Agent memory / learned rules |

## Project structure

```
bart-pmo-agent/
├── backend/
│   ├── agents/
│   │   ├── scout.py      # Case 1 — intake & routing
│   │   ├── beacon.py     # Case 2 — status & reporting
│   │   └── common.py     # Shared logic, audit, scoring
│   ├── api/routes.py     # REST API
│   ├── database.py       # SQLite models
│   ├── seed.py           # Demo data (41 requests, 5 projects)
│   ├── config.py
│   └── main.py           # FastAPI server
└── frontend/
    └── index.html        # Live demo dashboard
```

## Six demo scenarios

1. **Wake the intake** — capture, parse, cross-check, route  
2. **Chase the missing details** — automated email follow-up  
3. **Score, never approve** — 87% score but human must approve  
4. **KMG round table** — pre-sorted board for governance meeting  
5. **Status without chasing** — overnight Beacon collection  
6. **Memory in action** — applies past human corrections  

## Key constraint

```python
AUTO_APPROVE_ENABLED = False  # config.py — never changes
```

Even at 87% likelihood, the agent **cannot** auto-approve. It prepares everything and waits for a human click.

## Phase 1 scope (recommended)

- Scout: intake capture, parsing, cross-check, routing, missing-field chase  
- Beacon: status consolidation (phase 2)  
- SQLite database (swap for PostgreSQL in production)  
- SharePoint/Jira integrations (mocked in demo — wire real APIs next)  

## For your presentation

> *"The SharePoint form never stopped working. The watching stopped. Scout brings the watching back — but approval always stays human."*
