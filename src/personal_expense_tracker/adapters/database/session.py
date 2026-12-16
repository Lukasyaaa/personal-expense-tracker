from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from personal_expense_tracker.config import get_settings


def create_db_engine(database_url: str) -> Engine:
    """Створює рушій підключення до бази даних."""
    return create_engine(
        database_url,
        pool_pre_ping=True,
    )


def create_session_factory(
    engine: Engine,
) -> sessionmaker[Session]:
    """Створює фабрику сесій SQLAlchemy."""
    return sessionmaker(
        bind=engine,
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )


engine = create_db_engine(get_settings().database_url)
SessionLocal = create_session_factory(engine)


def get_session() -> Iterator[Session]:
    """Надає сесію бази даних і закриває її після використання."""
    with SessionLocal() as session:
        yield session