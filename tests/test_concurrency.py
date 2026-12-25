import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app import main
from app.db import Base, SessionLocal, engine
from app.models import Job, Tenant


def test_five_requests_one_credit(monkeypatch):
    # no worker here, so a failed job can't refund and confuse the count
    monkeypatch.setattr(main.process_job, "delay", lambda job_id: None)
    Base.metadata.create_all(engine)

    key = str(uuid.uuid4())
    with SessionLocal() as db:
        tenant = Tenant(name="test", api_key=key, credits=1)
        db.add(tenant)
        db.commit()

    client = TestClient(main.app)
    barrier = threading.Barrier(5)

    def send(i):
        barrier.wait()  # all 5 start together
        res = client.post(
            "/api/jobs/",
            json={"report": "march"},
            headers={"X-API-Key": key, "Idempotency-Key": f"req-{i}"},
        )
        return res.status_code

    with ThreadPoolExecutor(max_workers=5) as pool:
        codes = sorted(pool.map(send, range(5)))

    assert codes == [201, 402, 402, 402, 402]

    with SessionLocal() as db:
        assert db.get(Tenant, tenant.id).credits == 0
        assert db.query(Job).filter_by(tenant_id=tenant.id).count() == 1