"""Small PostgreSQL-backed authorization check; CI supplies a migrated pgvector database."""

import asyncio
import os
from collections.abc import Generator
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from knowledge_agent.core.auth import Principal, get_current_principal
from knowledge_agent.db.session import get_db
from knowledge_agent.main import app

pytestmark = pytest.mark.skipif(
    not os.environ.get("DATABASE_URL"), reason="Requires the PostgreSQL service used in CI."
)


def test_libraries_are_scoped_to_the_authenticated_user() -> None:
    database_url = os.environ["DATABASE_URL"]
    engine = create_engine(database_url, poolclass=NullPool)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    first_user = uuid4()
    second_user = uuid4()
    original_db = app.dependency_overrides.get(get_db)
    original_principal = app.dependency_overrides.get(get_current_principal)

    def db_override() -> Generator[Session, None, None]:
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = db_override
    app.dependency_overrides[get_current_principal] = lambda: Principal(user_id=first_user)

    async def request(method: str, path: str, **kwargs: object) -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            return await client.request(method, path, **kwargs)

    try:
        created = asyncio.run(request("POST", "/api/v1/libraries", json={"name": "Private notes"}))
        assert created.status_code == 201
        assert created.json()["name"] == "Private notes"

        app.dependency_overrides[get_current_principal] = lambda: Principal(user_id=second_user)
        isolated = asyncio.run(request("GET", "/api/v1/libraries"))
        assert isolated.status_code == 200
        assert isolated.json() == []
    finally:
        if original_db is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = original_db
        if original_principal is None:
            app.dependency_overrides.pop(get_current_principal, None)
        else:
            app.dependency_overrides[get_current_principal] = original_principal
        engine.dispose()
