"""
Integration tests for the auth flow. Run against a disposable test DB:
    DATABASE_URL=postgresql+asyncpg://maintenai:maintenai@localhost:5432/maintenai_test \
        pytest tests/ -v
"""
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


@pytest.mark.asyncio
async def test_register_and_login():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        register_payload = {
            "org_name": "Test Refinery",
            "full_name": "Test Engineer",
            "email": "engineer@test-refinery.example",
            "password": "SuperSecret123!",
        }
        register_resp = await client.post("/api/v1/auth/register", json=register_payload)
        assert register_resp.status_code == 201
        tokens = register_resp.json()
        assert "access_token" in tokens

        login_resp = await client.post(
            "/api/v1/auth/login",
            json={"email": register_payload["email"], "password": register_payload["password"]},
        )
        assert login_resp.status_code == 200

        me_resp = await client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        assert me_resp.status_code == 200
        assert me_resp.json()["email"] == register_payload["email"]


@pytest.mark.asyncio
async def test_login_wrong_password_rejected():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post(
            "/api/v1/auth/login",
            json={"email": "nobody@nowhere.example", "password": "wrong"},
        )
    assert resp.status_code == 401
