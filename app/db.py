import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DEFAULT_LOCAL_DB_URL = "postgresql+psycopg://jobs:jobs@localhost:5433/jobs"
database_url = os.getenv("DATABASE_URL", DEFAULT_LOCAL_DB_URL)


db_engine = create_engine(database_url, pool_pre_ping=True)


SessionFactory = sessionmaker(
    bind=db_engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class ModelBase(DeclarativeBase):
    """Shared base class for all SQLAlchemy ORM models."""

    pass