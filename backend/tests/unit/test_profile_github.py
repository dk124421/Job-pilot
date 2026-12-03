"""
JobPilot AI — Unit Tests: GitHub Profile Auto-Fetch & Experience/Education Updates
"""
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.endpoints.profile import (
    _merge_extracted_skills,
    _merge_github_projects,
    extract_github_username,
)
from app.main import create_app


class TestGitHubProfileImport:
    def test_extract_github_username_variants(self):
        assert extract_github_username("https://github.com/octocat") == "octocat"
        assert extract_github_username("https://github.com/octocat/") == "octocat"
        assert extract_github_username("github.com/octocat/hello-world") == "octocat"
        assert extract_github_username("@octocat") == "octocat"
        assert extract_github_username("octocat") == "octocat"
        assert extract_github_username("https://linkedin.com/in/octocat") is None
        assert extract_github_username("https://github.com/trending") is None
        assert extract_github_username("") is None

    def test_merge_github_projects_deduplicates(self):
        existing = [
            {
                "id": "manual-1",
                "name": "Portfolio",
                "description": "Personal site",
                "tech": ["Next.js"],
                "url": "https://example.org",
            },
            {
                "id": "gh-101",
                "name": "job-pilot",
                "description": "Old desc",
                "tech": ["Python"],
                "url": "https://github.com/dev/job-pilot",
                "stars": 1,
            },
        ]
        fetched = [
            {
                "id": "gh-101",
                "name": "job-pilot",
                "description": "Updated desc",
                "tech": ["Python", "FastAPI"],
                "url": "https://github.com/dev/job-pilot",
                "stars": 5,
                "source": "github",
            },
            {
                "id": "gh-102",
                "name": "ml-toolkit",
                "description": "ML utils",
                "tech": ["PyTorch"],
                "url": "https://github.com/dev/ml-toolkit",
                "stars": 3,
                "source": "github",
            },
        ]
        merged, added = _merge_github_projects(existing, fetched)
        assert added == 1
        assert len(merged) == 3
        assert merged[1]["stars"] == 5
        assert merged[2]["name"] == "ml-toolkit"

        skills = _merge_extracted_skills(["SQL"], fetched)
        assert "SQL" in skills
        assert "Python" in skills
        assert "FastAPI" in skills

    @pytest.mark.asyncio
    async def test_profile_github_autofetch_and_editable_sections(self):
        import uuid

        app = create_app()
        test_email = f"gh_{uuid.uuid4().hex[:8]}@example.com"
        password = "SecurePassword123!"
        mock_projects = [
            {
                "id": "gh-9001",
                "name": "jobpilot-demo",
                "description": "FastAPI and React career matcher",
                "tech": ["Python", "FastAPI", "React"],
                "url": "https://github.com/demo-user/jobpilot-demo",
                "stars": 7,
                "source": "github",
                "updated_at": "2026-12-01T10:00:00Z",
            }
        ]

        with patch(
            "app.api.v1.endpoints.profile.fetch_github_projects",
            new=AsyncMock(return_value=mock_projects),
        ), patch(
            "app.api.v1.endpoints.profile.fetch_github_user_avatar",
            new=AsyncMock(return_value="https://avatars.githubusercontent.com/u/12345?v=4"),
        ):
            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                reg = await client.post(
                    "/api/v1/auth/register",
                    json={
                        "email": test_email,
                        "password": password,
                        "full_name": "GH Tester",
                    },
                )
                assert reg.status_code == 201
                login = await client.post(
                    "/api/v1/auth/login",
                    json={"email": test_email, "password": password},
                )
                token = login.json()["access_token"]
                headers = {"Authorization": f"Bearer {token}"}

                # Adding github_url auto-fetches projects and updates experience/education with dates
                put_resp = await client.put(
                    "/api/v1/profile/",
                    headers=headers,
                    json={
                        "github_url": "https://github.com/demo-user",
                        "experiences": [
                            {
                                "id": "exp-1",
                                "title": "Software Intern",
                                "company": "Acme",
                                "start_date": "2026-05-01",
                                "end_date": "2026-07-31",
                                "is_current": False,
                                "description": "Built APIs",
                            }
                        ],
                        "educations": [
                            {
                                "id": "edu-1",
                                "degree": "B.Tech CSE",
                                "institution": "Sangam University",
                                "start_date": "2023-08-01",
                                "end_date": "",
                                "is_current": True,
                                "details": "8.6 CGPA",
                            }
                        ],
                    },
                )
                assert put_resp.status_code == 200
                prof = put_resp.json()
                assert prof["avatar_url"] == "https://avatars.githubusercontent.com/u/12345?v=4"
                assert len(prof["projects"]) == 1
                assert prof["projects"][0]["name"] == "jobpilot-demo"
                assert "FastAPI" in prof["skills"]
                assert prof["experiences"][0]["start_date"] == "2026-05-01"
                assert prof["educations"][0]["is_current"] is True
