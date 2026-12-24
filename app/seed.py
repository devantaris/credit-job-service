from app.db import Base, SessionLocal, engine
from app.models import Tenant

Base.metadata.create_all(engine)

tenants = [("Acme", "acme-key", 5), ("Globex", "globex-key", 5)]

with SessionLocal() as db:
    for name, key, credits in tenants:
        if not db.query(Tenant).filter_by(api_key=key).first():
            db.add(Tenant(name=name, api_key=key, credits=credits))
    db.commit()

print("seeded")