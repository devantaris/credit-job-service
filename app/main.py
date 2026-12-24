import uuid

from fastapi import Depends, FastAPI, Header, HTTPException

from app.db import SessionLocal
from app.models import Job, Tenant

app = FastAPI()


def get_db():
    with SessionLocal() as db:
        yield db


def get_tenant(x_api_key: str = Header(None), db=Depends(get_db)):
    tenant = db.query(Tenant).filter_by(api_key=x_api_key).first()
    if not tenant:
        raise HTTPException(401, "invalid api key")
    return tenant


def job_to_dict(job):
    return {
        "id": str(job.id),
        "status": job.status,
        "payload": job.payload,
        "result": job.result,
        "created_at": job.created_at.isoformat(),
    }


@app.get("/api/jobs/{job_id}/")
def get_job(job_id: uuid.UUID, tenant=Depends(get_tenant), db=Depends(get_db)):
    # filter by tenant too, so nobody can read someone else's job
    job = db.query(Job).filter_by(id=job_id, tenant_id=tenant.id).first()
    if not job:
        raise HTTPException(404, "job not found")
    return job_to_dict(job)