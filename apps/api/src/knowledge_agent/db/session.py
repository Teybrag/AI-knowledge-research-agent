"""Database engine and request-scoped session dependency."""

from collections.abc import Generator
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from knowledge_agent.core.config import get_settings


def _psycopg_url(database_url: str) -> str:
    """Normalize Supabase's Vercel pooler URL for psycopg."""
    parsed = urlsplit(database_url)
    scheme = parsed.scheme
    if scheme in {"postgres", "postgresql"}:
        scheme = "postgresql+psycopg"
    query = urlencode(
        [(key, value) for key, value in parse_qsl(parsed.query) if key != "supa"],
        doseq=True,
    )
    return urlunsplit((scheme, parsed.netloc, parsed.path, query, parsed.fragment))


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    settings = get_settings()
    database_url = _psycopg_url(settings.database_url)
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=settings.database_pool_size,
        max_overflow=settings.database_max_overflow,
        pool_recycle=300,
        connect_args={"prepare_threshold": None, "connect_timeout": 8},
    )
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
