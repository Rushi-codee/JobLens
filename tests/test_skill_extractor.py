"""Unit tests for src/skill_extractor.py (Phase 3)."""

from src.skill_extractor import SkillExtractor


def test_alias_normalization_and_deduplication():
    extractor = SkillExtractor()
    matches = extractor.extract(
        tags_and_skills="JS, ReactJS, ML, Python, python3",
        description_clean="Experience with JavaScript, React, Node.js, PostgreSQL, and Machine Learning.",
    )
    names = [m.canonical_skill for m in matches]
    assert "JavaScript" in names
    assert "React" in names
    assert "Node.js" in names
    assert "PostgreSQL" in names
    assert "Machine Learning" in names
    assert "Python" in names
    # No duplicate canonical skills for a single job
    assert len(names) == len(set(names))
    py_match = next(m for m in matches if m.canonical_skill == "Python")
    assert py_match.matched_in == "tagsAndSkills"


def test_short_skill_false_positive_prevention():
    extractor = SkillExtractor()
    prose = (
        "We are looking for candidates to go to client sites, email resumes, "
        "review Option C or Grade C guidelines, and work in a fast-paced environment."
    )
    matches = extractor.extract(tags_and_skills="", description_clean=prose)
    names = {m.canonical_skill for m in matches}
    assert "Go" not in names
    assert "C" not in names
    assert "R" not in names
    assert "AI" not in names


def test_java_does_not_match_javascript_only():
    extractor = SkillExtractor()
    matches = extractor.extract(tags_and_skills="JavaScript", description_clean="Frontend JavaScript role")
    names = {m.canonical_skill for m in matches}
    assert "JavaScript" in names
    assert "Java" not in names


def test_short_skills_match_when_explicitly_present():
    extractor = SkillExtractor()
    matches = extractor.extract(
        tags_and_skills="R, C, Go, AI",
        description_clean="Build backend services in Go and C, analytics in R, and AI workflows.",
    )
    names = {m.canonical_skill for m in matches}
    assert {"R", "C", "Go", "AI"}.issubset(names)


def test_empty_and_none_descriptions():
    extractor = SkillExtractor()
    assert extractor.extract(None, None) == []
    assert extractor.extract("", "") == []
