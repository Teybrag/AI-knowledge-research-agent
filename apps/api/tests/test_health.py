import asyncio

import httpx

from knowledge_agent.main import app


async def request(method: str, path: str, **kwargs: object) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


def test_health_reports_live_api() -> None:
    response = asyncio.run(request("GET", "/api/v1/health"))

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "AI Knowledge & Research Agent",
        "environment": "local",
    }


def test_root_points_to_openapi_docs() -> None:
    response = asyncio.run(request("GET", "/"))

    assert response.status_code == 200
    assert response.json()["docs"] == "/docs"


def test_openapi_includes_health_endpoint() -> None:
    response = asyncio.run(request("GET", "/openapi.json"))

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/ready" in response.json()["paths"]


def test_local_frontend_origin_is_allowed_by_cors() -> None:
    response = asyncio.run(
        request(
            "OPTIONS",
            "/api/v1/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
