import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, CheckConstraint, Column, DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid

from app.db import Base


def now():
    return datetime.now(timezone.utc)


class Tenant(Base):
    __tablename__ = "tenants"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    api_key = Column(String, unique=True, nullable=False)
    credits = Column(Integer, nullable=False, default=0)

    # db itself will refuse negative credits
    __table_args__ = (CheckConstraint("credits >= 0"),)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Uuid, primary_key=True, default=uuid.uuid4)
    tenant_id = Column(Integer, ForeignKey("tenants.id"), nullable=False)
    idempotency_key = Column(String, nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String, nullable=False, default="PENDING")
    result = Column(JSON)
    created_at = Column(DateTime(timezone=True), default=now)
    started_at = Column(DateTime(timezone=True))

    # same key can't be used twice by one tenant
    __table_args__ = (UniqueConstraint("tenant_id", "idempotency_key"),)