"""
JobPilot AI — Unit Tests: Skill Extractor
"""
import pytest
from app.ai.skill_extractor import extract_skills_from_text, normalize_skill_name


class TestSkillExtractor:
    def test_extracts_python(self):
        text = "I have 3 years of Python experience."
        skills = extract_skills_from_text(text)
        assert "Python" in skills

    def test_extracts_multiple_skills(self):
        text = "Experienced in Python, React, PostgreSQL, and Docker."
        skills = extract_skills_from_text(text)
        assert "Python" in skills
        assert "React" in skills
        assert "PostgreSQL" in skills
        assert "Docker" in skills

    def test_case_insensitive(self):
        text = "PYTHON developer with REACT experience"
        skills = extract_skills_from_text(text)
        assert "Python" in skills
        assert "React" in skills

    def test_empty_text(self):
        skills = extract_skills_from_text("")
        assert isinstance(skills, list)
        assert len(skills) == 0

    def test_no_false_positives_on_common_words(self):
        text = "The quick brown fox jumps over the lazy dog."
        skills = extract_skills_from_text(text)
        assert len(skills) == 0

    def test_extracts_ml_skills(self):
        text = "Machine learning with TensorFlow and PyTorch, NLP experience."
        skills = extract_skills_from_text(text)
        assert "Machine Learning" in skills
        assert "TensorFlow" in skills or "PyTorch" in skills

    def test_extracts_nodejs(self):
        text = "Built APIs using Node.js and Express.js"
        skills = extract_skills_from_text(text)
        assert "Node.js" in skills
        assert "Express.js" in skills

    def test_returns_sorted_deduplicated(self):
        text = "Python Python Python"
        skills = extract_skills_from_text(text)
        assert skills == sorted(set(skills))

    def test_normalize_skill_name(self):
        assert normalize_skill_name("python3") == "Python"
        assert normalize_skill_name("reactjs") == "React"
        assert normalize_skill_name("postgres") == "PostgreSQL"
