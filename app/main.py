import uuid

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Response
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError

from app.db import SessionLocal
from app.models import Job, Tenant
from app.worker import process_job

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


def find_job(db, tenant_id, key):
    return db.query(Job).filter_by(tenant_id=tenant_id, idempotency_key=key).first()


def replay(job, payload, response):
    if job.payload != payload:
        raise HTTPException(409, "key already used with a different payload")
    response.status_code = 200
    return job_to_dict(job)


@app.post("/api/jobs/", status_code=201)
def create_job(
    response: Response,
    payload: dict = Body(...),
    idempotency_key: str = Header(None),
    tenant=Depends(get_tenant),
    db=Depends(get_db),
):
    if not idempotency_key:
        raise HTTPException(400, "Idempotency-Key header is required")

    tenant_id = tenant.id

    # retry of an old request: no charge
    old = find_job(db, tenant_id, idempotency_key)
    if old:
        return replay(old, payload, response)

    # check and deduct in one query, so two requests can't both take the last credit
    charged = db.execute(
        update(Tenant)
        .where(Tenant.id == tenant_id, Tenant.credits > 0)
        .values(credits=Tenant.credits - 1)
    )
    if charged.rowcount == 0:
        db.rollback()
        # a twin request may have just used the last credit
        old = find_job(db, tenant_id, idempotency_key)
        if old:
            return replay(old, payload, response)
        raise HTTPException(402, "not enough credits")

    job = Job(tenant_id=tenant_id, idempotency_key=idempotency_key, payload=payload)
    db.add(job)
    try:
        db.commit()  # credit and job are saved together
    except IntegrityError:
        db.rollback()  # this also gives the credit back
        return replay(find_job(db, tenant_id, idempotency_key), payload, response)
    
    process_job.delay(str(job.id)) 
    return job_to_dict(job)


@app.get("/api/jobs/{job_id}/")
def get_job(job_id: uuid.UUID, tenant=Depends(get_tenant), db=Depends(get_db)):
    # filter by tenant too, so nobody can read someone else's job
    job = db.query(Job).filter_by(id=job_id, tenant_id=tenant.id).first()
    if not job:
        raise HTTPException(404, "job not found")
    return job_to_dict(job)