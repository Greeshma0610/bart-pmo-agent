from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import DATA_DIR, DB_PATH


class Base(DeclarativeBase):
    pass


class Request(Base):
    __tablename__ = "requests"

    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    division = Column(String, nullable=False)
    submitter = Column(String, nullable=False)
    purpose = Column(Text, default="")
    funding_source = Column(String, default="")
    timeline = Column(String, default="")
    why_not_existing = Column(Text, default="")
    status = Column(String, default="new")  # new, incomplete, routed, awaiting_approval, approved, declined
    owner = Column(String, default="")
    completeness = Column(Integer, default=0)
    approval_score = Column(Float, nullable=True)
    submitted_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    routed_at = Column(DateTime, nullable=True)
    notes = Column(Text, default="")


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    division = Column(String, nullable=False)
    owner = Column(String, nullable=False)
    status = Column(String, default="no_update")  # on_track, at_risk, no_update
    source = Column(String, default="jira")  # jira, ms_project, excel
    last_updated = Column(DateTime, nullable=True)


class DistrictTool(Base):
    __tablename__ = "district_tools"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    category = Column(String, default="")
    coverage_note = Column(Text, default="")


class Owner(Base):
    __tablename__ = "owners"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    team = Column(String, nullable=False)
    division_focus = Column(String, default="")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String, nullable=True)
    project_id = Column(String, nullable=True)
    agent = Column(String, nullable=False)
    step = Column(String, nullable=False)  # SEE, CHECK, PREPARE, STOP
    action = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Memory(Base):
    __tablename__ = "memories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_text = Column(Text, nullable=False)
    source = Column(String, default="")
    confidence = Column(String, default="new")  # new, high, locked
    applied_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ChaseLog(Base):
    __tablename__ = "chase_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    request_id = Column(String, nullable=True)
    project_id = Column(String, nullable=True)
    channel = Column(String, default="email")
    message = Column(Text, nullable=False)
    sent_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    replied = Column(Boolean, default=False)


DATA_DIR.mkdir(parents=True, exist_ok=True)
engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
