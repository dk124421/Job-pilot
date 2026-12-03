"""
JobPilot AI — Unit Tests: Matching Engine
"""
import pytest
from app.matching.engine import MatchInput, compute_match


class TestMatchingEngine:
    @pytest.mark.asyncio
    async def test_compute_match_perfect_skill_match(self):
        match_input = MatchInput(
            candidate_skills=["Python", "FastAPI", "Docker", "PostgreSQL"],
            candidate_experience_level="junior",
            candidate_years_experience=2.0,
            candidate_degree="B.Tech",
            candidate_location="Bangalore",
            candidate_preferred_roles=["Backend Developer"],
            candidate_preferred_locations=["Bangalore"],
            candidate_remote_preference="hybrid",
            candidate_embedding=None,
            job_id="test-job-1",
            job_title="Junior Backend Developer (Python)",
            job_required_skills=["Python", "FastAPI", "Docker"],
            job_preferred_skills=["PostgreSQL"],
            job_experience_level="junior",
            job_location="Bangalore",
            job_is_remote=False,
            job_description="Seeking a Junior Backend Developer skilled in Python, FastAPI, and Docker in Bangalore.",
            job_embedding=None,
        )

        result = await compute_match(match_input)
        assert result.overall_score >= 60
        assert "python" in result.skill_gap.matched
        assert "fastapi" in result.skill_gap.matched
        assert len(result.skill_gap.missing) == 0

    @pytest.mark.asyncio
    async def test_compute_match_zero_skills(self):
        match_input = MatchInput(
            candidate_skills=[],
            candidate_experience_level="fresher",
            candidate_years_experience=0,
            candidate_degree=None,
            candidate_location="Delhi",
            candidate_preferred_roles=[],
            candidate_preferred_locations=[],
            candidate_remote_preference=None,
            candidate_embedding=None,
            job_id="test-job-2",
            job_title="Senior Rust Systems Engineer",
            job_required_skills=["Rust", "Kubernetes", "C++"],
            job_preferred_skills=["Linux"],
            job_experience_level="senior",
            job_location="San Francisco",
            job_is_remote=False,
            job_description="Looking for senior systems engineers with 7+ years of Rust experience.",
            job_embedding=None,
        )

        result = await compute_match(match_input)
        assert result.overall_score < 40
        assert len(result.skill_gap.matched) == 0
        assert "rust" in result.skill_gap.missing
