from datetime import datetime, timedelta, timezone

from database import (
    DistrictTool,
    Memory,
    Owner,
    Project,
    Request,
    SessionLocal,
    init_db,
)


def seed_database() -> None:
    init_db()
    db = SessionLocal()
    try:
        if db.query(Request).count() > 0:
            return

        owners = [
            Owner(id="okafor", name="J. Okafor", team="Enterprise Applications", division_focus="Rail Operations"),
            Owner(id="lindqvist", name="P. Lindqvist", team="Data", division_focus="Customer Access"),
            Owner(id="whitlock", name="D. Whitlock", team="Maintenance", division_focus="Maintenance"),
        ]
        db.add_all(owners)

        tools = [
            DistrictTool(
                id="ops-insight",
                name="Ops Insight (Power BI)",
                category="analytics",
                coverage_note="Covers roughly 70% of operational dashboards",
            ),
            DistrictTool(
                id="swiftly",
                name="Swiftly transit feed",
                category="transit",
                coverage_note="Supplies live vehicle data — reusable",
            ),
            DistrictTool(
                id="powerbi-photos",
                name="Station asset Power BI workspace",
                category="analytics",
                coverage_note="Already covers station asset photo logging",
            ),
        ]
        db.add_all(tools)

        now = datetime.now(timezone.utc)
        requests = [
            Request(
                id="REQ-2026-0412",
                title="Real-time bus bridging dashboard",
                division="Rail Operations",
                submitter="M. Delgado",
                purpose="Reroute riders during rail outages",
                funding_source="",
                timeline="",
                why_not_existing="",
                status="new",
                completeness=40,
                submitted_at=now - timedelta(hours=2),
            ),
            Request(
                id="REQ-2026-0398",
                title="Contractor badge tracking tool",
                division="Maintenance",
                submitter="R. Okonkwo",
                purpose="Track contractor badges on yard access",
                funding_source="",
                timeline="",
                why_not_existing="",
                status="incomplete",
                completeness=20,
                submitted_at=now - timedelta(days=6),
            ),
            Request(
                id="REQ-2023-1187",
                title="Station asset photo log",
                division="Customer Access",
                submitter="A. Chen",
                purpose="Photo log for station assets",
                funding_source="Customer Access ops",
                timeline="Q4 2023",
                why_not_existing="Need mobile capture",
                status="new",
                completeness=100,
                notes="duplicate",
                submitted_at=now - timedelta(days=400),
            ),
        ]
        for i in range(38):
            requests.append(
                Request(
                    id=f"REQ-2023-{1100 + i}",
                    title=f"Backlog request {i + 1}",
                    division=["Rail Operations", "Maintenance", "Customer Access"][i % 3],
                    submitter=f"Submitter {i + 1}",
                    purpose="Legacy backlog item",
                    status="new",
                    completeness=30,
                    submitted_at=now - timedelta(days=900 + i),
                )
            )
        db.add_all(requests)

        projects = [
            Project(id="PRJ-001", name="Fare gate telemetry", division="Rail Operations", owner="P. Lindqvist", status="on_track", source="jira"),
            Project(id="PRJ-002", name="Yard resurfacing phase 2", division="Maintenance", owner="D. Whitlock", status="at_risk", source="ms_project"),
            Project(id="PRJ-003", name="Station wayfinding refresh", division="Customer Access", owner="A. Bhatt", status="on_track", source="excel"),
            Project(id="PRJ-004", name="Radio replacement", division="Operations Tech", owner="M. Serrano", status="no_update", source="jira"),
            Project(id="PRJ-005", name="Platform lighting upgrade", division="Maintenance", owner="D. Whitlock", status="no_update", source="ms_project"),
        ]
        db.add_all(projects)

        memories = [
            Memory(
                rule_text="Check Power BI workspaces before asking anyone for funding.",
                source="Corrected 11 Jun · applied 9 times",
                confidence="high",
                applied_count=9,
            ),
            Memory(
                rule_text="Rail Operations wants status pings Monday morning, not Friday afternoon.",
                source="From conversation 22 Jul",
                confidence="high",
                applied_count=4,
            ),
            Memory(
                rule_text="Never close a project without the owner saying so, even if the tracker looks finished.",
                source="Corrected 4 Aug",
                confidence="locked",
                applied_count=2,
            ),
        ]
        db.add_all(memories)
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
    print("Database seeded.")
