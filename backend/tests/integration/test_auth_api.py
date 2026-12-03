"""
JobPilot AI — Integration Tests: Auth API
"""
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import create_app


@pytest.fixture
def app():
    return create_app()


class TestAuthIntegration:
    @pytest.mark.asyncio
    async def test_health_check(self, app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/health")
            assert resp.status_code == 200
            data = resp.json()
            assert data["status"] == "ok"
            assert data["app"] == "JobPilot AI"

    @pytest.mark.asyncio
    async def test_register_and_login(self, app):
        import uuid
        test_email = f"user_{uuid.uuid4().hex[:8]}@example.com"
        test_password = "SecurePassword123!"

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            # 1. Register
            reg_resp = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": test_email,
                    "password": test_password,
                    "full_name": "Test User",
                },
            )
            assert reg_resp.status_code in (200, 201)
            reg_data = reg_resp.json()
            assert reg_data["email"] == test_email

            # 2. Login
            login_resp = await client.post(
                "/api/v1/auth/login",
                json={
                    "email": test_email,
                    "password": test_password,
                },
            )
            assert login_resp.status_code == 200
            tokens = login_resp.json()
            assert "access_token" in tokens
            token = tokens["access_token"]

            # 3. Get /me
            me_resp = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert me_resp.status_code == 200
            me_data = me_resp.json()
            assert me_data["email"] == test_email
            assert me_data["full_name"] == "Test User"
