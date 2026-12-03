"""
JobPilot AI — Seed Data Script
Inserts clearly-labeled development/demo jobs.
NEVER represents real live jobs.
"""
from __future__ import annotations

import asyncio
import logging
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.database import AsyncSessionLocal, init_db
from app.models import Job, JobSource

logger = logging.getLogger(__name__)

SEED_JOB_SOURCE = {
    "name": "seed_data",
    "display_name": "JobPilot Demo Data",
    "source_type": "seed",
    "is_active": True,
}

SEED_JOBS = [
    # ── ML / AI ────────────────────────────────────────────────────────────────
    {
        "title": "Machine Learning Engineer",
        "company": "DataCore AI",
        "location": "Bengaluru, Karnataka",
        "is_remote": False,
        "is_hybrid": True,
        "employment_type": "full-time",
        "experience_level": "mid",
        "salary_min": 1200000,
        "salary_max": 2000000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "We are looking for a Machine Learning Engineer to join our growing AI team. "
            "You will design, build, and deploy ML models that power our core products. "
            "You will work closely with data engineers and product managers to deliver "
            "real business value through AI."
        ),
        "requirements": (
            "3+ years of experience in machine learning. "
            "Strong Python skills. Experience with TensorFlow or PyTorch. "
            "Knowledge of SQL and data processing pipelines. "
            "Experience deploying models to production."
        ),
        "responsibilities": (
            "Design and implement ML pipelines. "
            "Train and evaluate models. "
            "Collaborate with data and product teams. "
            "Monitor model performance in production."
        ),
        "skills_required": ["Python", "Machine Learning", "TensorFlow", "PyTorch", "SQL", "Docker"],
        "skills_preferred": ["AWS", "Kubernetes", "MLflow"],
        "source_job_id": "seed_ml_001",
    },
    {
        "title": "Junior Data Scientist",
        "company": "Analytics Co.",
        "location": "Pune, Maharashtra",
        "is_remote": False,
        "is_hybrid": False,
        "employment_type": "full-time",
        "experience_level": "junior",
        "salary_min": 600000,
        "salary_max": 1000000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Join our data science team as a junior data scientist. "
            "You will work on real-world data analysis problems, build predictive models, "
            "and create insightful visualizations to support business decisions."
        ),
        "requirements": (
            "Bachelor's degree in Computer Science, Statistics, or related field. "
            "1-2 years of experience or strong project portfolio. "
            "Python, Pandas, NumPy, Scikit-learn. "
            "Good understanding of statistics."
        ),
        "responsibilities": (
            "Analyze datasets to extract insights. "
            "Build and evaluate statistical models. "
            "Create dashboards and reports. "
            "Support senior data scientists."
        ),
        "skills_required": ["Python", "Pandas", "NumPy", "Scikit-learn", "SQL"],
        "skills_preferred": ["Tableau", "Seaborn", "Matplotlib"],
        "source_job_id": "seed_ds_001",
    },
    {
        "title": "AI Research Intern",
        "company": "NextGen Labs",
        "location": "Hyderabad, Telangana",
        "is_remote": True,
        "is_hybrid": False,
        "employment_type": "internship",
        "experience_level": "fresher",
        "salary_min": 20000,
        "salary_max": 40000,
        "salary_currency": "INR",
        "salary_period": "monthly",
        "description": (
            "Exciting internship opportunity for final-year students interested in AI research. "
            "Work on cutting-edge NLP and computer vision projects. "
            "Fully remote — work from anywhere in India."
        ),
        "requirements": (
            "Final year B.Tech/B.E. or M.Tech student. "
            "Strong Python skills. "
            "Familiarity with PyTorch or TensorFlow. "
            "Interest in NLP, CV, or reinforcement learning."
        ),
        "responsibilities": (
            "Assist researchers in building and testing models. "
            "Literature review and experiment documentation. "
            "Data collection and preprocessing."
        ),
        "skills_required": ["Python", "PyTorch", "NLP", "Machine Learning"],
        "skills_preferred": ["Hugging Face", "Computer Vision"],
        "source_job_id": "seed_intern_001",
    },
    # ── Backend ────────────────────────────────────────────────────────────────
    {
        "title": "Backend Developer (Python)",
        "company": "TechStack Solutions",
        "location": "Mumbai, Maharashtra",
        "is_remote": False,
        "is_hybrid": True,
        "employment_type": "full-time",
        "experience_level": "junior",
        "salary_min": 700000,
        "salary_max": 1400000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "We are looking for a Python backend developer to build scalable REST APIs "
            "and microservices. You will work with our engineering team on exciting "
            "product features."
        ),
        "requirements": (
            "1-3 years of Python backend experience. "
            "FastAPI or Django. PostgreSQL. Redis. Docker. "
            "Understanding of REST API design principles."
        ),
        "responsibilities": (
            "Design and implement REST APIs. "
            "Write unit tests. "
            "Participate in code reviews. "
            "Optimize database queries."
        ),
        "skills_required": ["Python", "FastAPI", "PostgreSQL", "Docker", "REST API"],
        "skills_preferred": ["Redis", "AWS", "CI/CD"],
        "source_job_id": "seed_be_001",
    },
    {
        "title": "Full Stack Developer",
        "company": "WebCraft India",
        "location": "Remote",
        "is_remote": True,
        "is_hybrid": False,
        "employment_type": "full-time",
        "experience_level": "mid",
        "salary_min": 1000000,
        "salary_max": 1800000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Join our remote-first engineering team as a full stack developer. "
            "Build modern web applications using React and Node.js. "
            "Fully remote position with flexible hours."
        ),
        "requirements": (
            "3+ years of full stack experience. "
            "React, TypeScript, Node.js, PostgreSQL. "
            "Experience with REST APIs. "
            "Git, CI/CD."
        ),
        "responsibilities": (
            "Build and maintain full stack features. "
            "Write clean, testable code. "
            "Collaborate with designers and product managers."
        ),
        "skills_required": ["React", "TypeScript", "Node.js", "PostgreSQL", "REST API", "Git"],
        "skills_preferred": ["Next.js", "Docker", "AWS"],
        "source_job_id": "seed_fs_001",
    },
    # ── Frontend ───────────────────────────────────────────────────────────────
    {
        "title": "Frontend Developer (React)",
        "company": "UIverse Pvt Ltd",
        "location": "Chennai, Tamil Nadu",
        "is_remote": False,
        "is_hybrid": True,
        "employment_type": "full-time",
        "experience_level": "junior",
        "salary_min": 500000,
        "salary_max": 1000000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Join our UI team building beautiful, accessible, high-performance web "
            "interfaces. You'll work closely with our design team and backend engineers."
        ),
        "requirements": (
            "1-2 years React experience. "
            "TypeScript, Tailwind CSS. HTML5, CSS3. "
            "Familiarity with REST APIs."
        ),
        "responsibilities": (
            "Implement UI components. "
            "Ensure responsive design. "
            "Optimize frontend performance. "
            "Write component tests."
        ),
        "skills_required": ["React", "TypeScript", "JavaScript", "Tailwind CSS"],
        "skills_preferred": ["Next.js", "Figma", "Vitest"],
        "source_job_id": "seed_fe_001",
    },
    # ── DevOps ─────────────────────────────────────────────────────────────────
    {
        "title": "DevOps Engineer",
        "company": "CloudOps Systems",
        "location": "Bengaluru, Karnataka",
        "is_remote": False,
        "is_hybrid": False,
        "employment_type": "full-time",
        "experience_level": "mid",
        "salary_min": 1200000,
        "salary_max": 2200000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Lead our cloud infrastructure, CI/CD pipelines, and site reliability. "
            "Work with development teams to build scalable, secure cloud architecture."
        ),
        "requirements": (
            "3+ years DevOps experience. "
            "AWS or GCP. Docker, Kubernetes. "
            "CI/CD (Jenkins, GitHub Actions). "
            "Linux, Bash."
        ),
        "responsibilities": (
            "Manage cloud infrastructure. "
            "Build CI/CD pipelines. "
            "Monitor and optimize system performance. "
            "Implement security best practices."
        ),
        "skills_required": ["AWS", "Docker", "Kubernetes", "Linux", "CI/CD", "Shell/Bash"],
        "skills_preferred": ["Terraform", "Ansible", "Prometheus"],
        "source_job_id": "seed_devops_001",
    },
    # ── Internships ────────────────────────────────────────────────────────────
    {
        "title": "Software Engineering Intern",
        "company": "StartupHub Incubator",
        "location": "Delhi NCR",
        "is_remote": True,
        "is_hybrid": True,
        "employment_type": "internship",
        "experience_level": "fresher",
        "salary_min": 15000,
        "salary_max": 30000,
        "salary_currency": "INR",
        "salary_period": "monthly",
        "description": (
            "6-month internship for B.Tech/BCA students. "
            "Work on real projects with mentorship from senior engineers. "
            "Flexible remote/hybrid arrangement."
        ),
        "requirements": (
            "Pursuing B.Tech/BCA (any year). "
            "Basic knowledge of any programming language. "
            "Eagerness to learn."
        ),
        "responsibilities": (
            "Assist in building features. "
            "Write documentation. "
            "Participate in code reviews. "
            "Learn from senior engineers."
        ),
        "skills_required": ["Python", "JavaScript", "Git"],
        "skills_preferred": ["React", "SQL"],
        "source_job_id": "seed_swe_intern_001",
    },
    {
        "title": "NLP Engineer",
        "company": "LanguageAI Corp",
        "location": "Remote",
        "is_remote": True,
        "is_hybrid": False,
        "employment_type": "full-time",
        "experience_level": "mid",
        "salary_min": 1500000,
        "salary_max": 2800000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Build next-generation NLP systems for enterprise customers. "
            "Work on LLM fine-tuning, RAG pipelines, and production NLP deployment."
        ),
        "requirements": (
            "3+ years NLP experience. "
            "Deep learning frameworks (PyTorch/TensorFlow). "
            "Hugging Face Transformers. "
            "Experience with LLMs."
        ),
        "responsibilities": (
            "Design NLP architectures. "
            "Fine-tune language models. "
            "Build RAG pipelines. "
            "Deploy NLP services."
        ),
        "skills_required": ["Python", "NLP", "PyTorch", "Hugging Face", "LLM", "RAG"],
        "skills_preferred": ["AWS", "Docker", "FastAPI"],
        "source_job_id": "seed_nlp_001",
    },
    {
        "title": "Android Developer",
        "company": "MobileFirst India",
        "location": "Bengaluru, Karnataka",
        "is_remote": False,
        "is_hybrid": True,
        "employment_type": "full-time",
        "experience_level": "junior",
        "salary_min": 600000,
        "salary_max": 1200000,
        "salary_currency": "INR",
        "salary_period": "annual",
        "description": (
            "Build Android applications used by millions of users across India. "
            "Work with Kotlin, Jetpack Compose, and modern Android architecture."
        ),
        "requirements": (
            "1-3 years Android development. "
            "Kotlin, Java. "
            "Jetpack Compose. "
            "REST API integration. "
            "Git."
        ),
        "responsibilities": (
            "Develop Android app features. "
            "Write unit and UI tests. "
            "Optimize app performance. "
            "Publish updates to Play Store."
        ),
        "skills_required": ["Android", "Kotlin", "Java", "REST API", "Git"],
        "skills_preferred": ["Firebase", "CI/CD"],
        "source_job_id": "seed_android_001",
    },
    # Intentional duplicates for dedup testing
    {
        "title": "Machine Learning Engineer",
        "company": "DataCore AI",
        "location": "Bengaluru, Karnataka",
        "is_remote": False,
        "is_hybrid": True,
        "employment_type": "full-time",
        "experience_level": "mid",
        "description": "Duplicate listing for deduplication testing.",
        "skills_required": ["Python", "Machine Learning", "TensorFlow"],
        "source_job_id": "seed_ml_001_dup",  # Different source ID but same content
        "is_duplicate": True,
        "duplicate_of_source_id": "seed_ml_001",
    },
]


async def seed_database() -> None:
    logging.basicConfig(level=logging.INFO)
    await init_db()

    async with AsyncSessionLocal() as db:
        # Create/get seed job source
        from sqlalchemy import select

        source_result = await db.execute(
            select(JobSource).where(JobSource.name == "seed_data")
        )
        source = source_result.scalar_one_or_none()
        if not source:
            source = JobSource(**SEED_JOB_SOURCE)
            db.add(source)
            await db.flush()
            logger.info("Created seed job source: %s", source.id)

        # Insert jobs
        inserted = 0
        skipped = 0
        now = datetime.now(timezone.utc)

        for i, job_data in enumerate(SEED_JOBS):
            # Check for existing
            source_job_id = job_data.get("source_job_id", f"seed_{i}")
            existing = await db.execute(
                select(Job).where(
                    Job.source_id == source.id, Job.source_job_id == source_job_id
                )
            )
            if existing.scalar_one_or_none():
                skipped += 1
                continue

            # Set dates
            job_data["source_id"] = source.id
            job_data["is_seed_data"] = True
            job_data["is_active"] = True
            job_data["posted_at"] = now - timedelta(days=i % 30)
            job_data["fetched_at"] = now
            job_data.setdefault("salary_currency", "INR")
            job_data.setdefault("salary_period", "annual")
            job_data.setdefault("skills_preferred", [])
            job_data.setdefault("process_status", "completed")
            job_data.setdefault("embedding_status", "pending")

            # Remove non-model fields
            job_data.pop("duplicate_of_source_id", None)

            job = Job(**job_data)
            db.add(job)
            inserted += 1

        await db.commit()
        logger.info("Seed complete: %d inserted, %d skipped.", inserted, skipped)


if __name__ == "__main__":
    asyncio.run(seed_database())
