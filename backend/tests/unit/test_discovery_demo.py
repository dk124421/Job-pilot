"""
JobPilot AI — Unit & Endpoint Tests: Multi-Source Job Discovery Demo
"""
import pytest
from fastapi.testclient import TestClient

from app.discovery.service import (
    ACADEMIC_DISCLAIMER,
    FUTURE_SCOPE_LABEL,
    analyze_resume_against_jobs,
    filter_demo_jobs,
    get_filter_options,
    load_demo_jobs,
)
from app.main import app


class TestMultiSourceDiscoveryDemo:
    def test_dataset_fields_and_allowed_sources(self):
        jobs = load_demo_jobs()
        assert len(jobs) >= 10
        allowed_sources = {
            "Company Career Page",
            "Authorized Public API",
            "Manually Curated Listing",
            "Demo Dataset",
        }
        seen_sources = set()
        restricted_domains = ("linkedin.com", "internshala.com", "unstop.com")
        for job in jobs:
            assert job.job_title
            assert job.company_name
            assert job.location
            assert job.employment_type
            assert job.experience_level
            assert job.work_mode in {"Remote", "Hybrid", "On-site"}
            assert len(job.required_skills) >= 3
            assert job.job_description
            assert job.source_name in allowed_sources
            assert job.original_application_url.startswith("https://")
            assert not any(dom in job.original_application_url.lower() for dom in restricted_domains)
            assert job.posted_date
            seen_sources.add(job.source_name)

        assert seen_sources == allowed_sources

    def test_filters_cover_all_dimensions(self):
        opts = get_filter_options()
        assert "Python" in opts.skills
        assert "Remote" in opts.work_modes
        assert len(opts.locations) >= 3
        assert len(opts.job_roles) >= 4
        assert len(opts.experience_levels) >= 3
        assert len(opts.employment_types) >= 3

        remote_python = filter_demo_jobs(skills=["Python"], work_mode="Remote")
        assert len(remote_python) >= 1
        assert all(j.work_mode == "Remote" and "Python" in j.required_skills for j in remote_python)

        internships = filter_demo_jobs(employment_type="Internship", experience_level="Entry-level")
        assert len(internships) >= 1
        assert all(j.employment_type == "Internship" for j in internships)

        analysts = filter_demo_jobs(job_role="Data Analyst", location="Bengaluru, India")
        assert len(analysts) >= 1
        assert all(j.job_role == "Data Analyst" and j.location == "Bengaluru, India" for j in analysts)

    def test_resume_skill_extraction_and_gap_recommendations(self):
        sample_resume = (
            "Computer Science graduate skilled in Python, SQL, Pandas, Data Analysis, and Git. "
            "Built REST API services with FastAPI and Docker."
        )
        analysis = analyze_resume_against_jobs(sample_resume)
        assert analysis["disclaimer"] == ACADEMIC_DISCLAIMER
        assert analysis["future_scope"] == FUTURE_SCOPE_LABEL
        assert "Python" in analysis["extracted_skills"]
        assert "SQL" in analysis["extracted_skills"]
        assert "Docker" in analysis["extracted_skills"]
        assert len(analysis["recommendations"]) == len(load_demo_jobs())

        top = analysis["recommendations"][0]
        assert top.qualitative_match in {
            "Excellent Match",
            "Strong Match",
            "Good Match",
            "Moderate Match",
            "Developing Match",
        }
        assert len(top.matched_skills) >= 1
        assert len(top.skill_gap_recommendations) == len(top.missing_skills)

    def test_api_endpoints_work_without_auth(self):
        with TestClient(app) as client:
            res = client.get("/api/v1/discovery/jobs?work_mode=Remote")
            assert res.status_code == 200
            body = res.json()
            assert body["disclaimer"] == ACADEMIC_DISCLAIMER
            assert body["future_scope"] == FUTURE_SCOPE_LABEL
            assert body["total"] >= 1
            assert all(item["work_mode"] == "Remote" for item in body["items"])

            analyze_res = client.post(
                "/api/v1/discovery/analyze-text",
                json={
                    "resume_text": "Experienced in Python, JavaScript, TypeScript, React, Next.js, Tailwind CSS, HTML, CSS, Docker, PostgreSQL, and Git.",
                },
            )
            assert analyze_res.status_code == 200
            abody = analyze_res.json()
            assert "React" in abody["extracted_skills"]
            assert abody["total_matched_jobs"] >= 1
            top_rec = abody["recommendations"][0]
            assert top_rec["qualitative_match"] in {
                "Excellent Match",
                "Strong Match",
                "Good Match",
                "Moderate Match",
                "Developing Match",
            }
            assert top_rec["matched_count"] + len(top_rec["missing_skills"]) == top_rec["total_required"]
            assert top_rec["job"]["original_application_url"].startswith("https://")

            txt_res = client.post(
                "/api/v1/discovery/analyze-file",
                files={"file": ("resume.txt", b"Skills: Python, FastAPI, PostgreSQL, Docker", "text/plain")},
            )
            assert txt_res.status_code == 200
            tbody = txt_res.json()
            assert "FastAPI" in tbody["extracted_skills"]
            assert tbody["source_label"] == "Uploaded File: resume.txt"

            hist_res = client.get("/api/v1/discovery/history")
            assert hist_res.status_code == 200
            assert len(hist_res.json()) >= 2
