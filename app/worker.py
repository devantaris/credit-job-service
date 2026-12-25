import random
import time
import uuid

from celery import Celery
from sqlalchemy import update

from app.db import SessionLocal
from app.models import Job, Tenant, now

celery = Celery("jobs", broker="redis://localhost:6379/0")


def change_status(db, job_id, old, new, **extra):
    # only works if the job is still in the old status
    done = db.execute(
        update(Job)
        .where(Job.id == job_id, Job.status == old)
        .values(status=new, **extra)
    )
    return done.rowcount == 1


@celery.task
def process_job(job_id):
    job_id = uuid.UUID(job_id)

    with SessionLocal() as db:
        if not change_status(db, job_id, "PENDING", "PROCESSING", started_at=now()):
            return
        db.commit()

        try:
            time.sleep(1)
            if random.random() < 0.25:
                raise Exception("report generation failed")

            change_status(db, job_id, "PROCESSING", "COMPLETED", result={"message": "report ready"})
        except Exception as e:
            # refund only if we are the one who marked it failed
            if change_status(db, job_id, "PROCESSING", "FAILED", result={"error": str(e)}):
                job = db.get(Job, job_id)
                db.execute(
                    update(Tenant)
                    .where(Tenant.id == job.tenant_id)
                    .values(credits=Tenant.credits + 1)
                )

        db.commit()  # status and refund are saved together
