"""Skill extraction and normalization engine for JobLens.

Loads a configurable taxonomy from data/skill_taxonomy.json and extracts
canonical technical skills from structured tags (tagsAndSkills) and
cleaned job descriptions using boundary-safe Regex matching.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_TAXONOMY_PATH = Path(__file__).resolve().parent.parent / "data" / "skill_taxonomy.json"

# Context words that commonly follow "Go" as a normal English verb rather than the language
_GO_VERB_FOLLOWERS = re.compile(
    r"^\s+(?:to|for|through|ahead|live|beyond|on|in|out|up|back|with|into|over|under|about|from|at|by)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SkillMatch:
    """Represents a single canonical skill extracted for a job posting."""

    canonical_skill: str
    category: str
    matched_in: str  # "tagsAndSkills", "jobDescription", or "tagsAndSkills+jobDescription"
    evidence: str


def _compile_boundary_pattern(alias: str, case_sensitive: bool = False) -> re.Pattern[str]:
    """Compile a boundary-aware regex for an alias, supporting symbols like C++, C#, .NET, CI/CD."""
    escaped = re.escape(alias)
    # Allow optional whitespace flexibility inside multi-word phrases
    escaped = escaped.replace(r"\ ", r"\s+")
    pattern = rf"(?<![A-Za-z0-9_+#.]){escaped}(?![A-Za-z0-9_+#.])"
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.compile(pattern, flags)


class SkillExtractor:
    """Configurable Regex-based skill extractor with alias normalization and false-positive guards."""

    def __init__(self, taxonomy_path: Path | str | None = None) -> None:
        path = Path(taxonomy_path) if taxonomy_path else DEFAULT_TAXONOMY_PATH
        with path.open("r", encoding="utf-8") as f:
            data = json.load(f)

        self.skills_meta: list[dict[str, Any]] = []
        for entry in data.get("skills", []):
            canonical = entry["canonical"]
            category = entry["category"]
            ci_patterns = [
                (alias, _compile_boundary_pattern(alias, case_sensitive=False))
                for alias in entry.get("aliases", [])
            ]
            cs_patterns = [
                (alias, _compile_boundary_pattern(alias, case_sensitive=True))
                for alias in entry.get("case_sensitive_aliases", [])
            ]
            tag_only = {t.lower().strip() for t in entry.get("tag_only_aliases", [])}
            self.skills_meta.append(
                {
                    "canonical": canonical,
                    "category": category,
                    "ci_patterns": ci_patterns,
                    "cs_patterns": cs_patterns,
                    "tag_only": tag_only,
                }
            )

    def _match_in_text(self, text: str, meta: dict[str, Any], is_tags: bool = False) -> str | None:
        """Return matched evidence string if skill is found in text, else None."""
        if not text:
            return None

        # 1. Exact comma/pipe-separated tag tokens for short/ambiguous skills (e.g. "R", "C", "Go", "AI")
        if is_tags and meta["tag_only"]:
            tokens = [t.strip().lower() for t in re.split(r"[,;|/]+", text) if t.strip()]
            for tok in tokens:
                if tok in meta["tag_only"]:
                    return tok

        # 2. Case-insensitive boundary patterns
        for alias, pat in meta["ci_patterns"]:
            m = pat.search(text)
            if m:
                return m.group(0)

        # 3. Case-sensitive boundary patterns (for R, C, Go, AI in prose)
        for alias, pat in meta["cs_patterns"]:
            for m in pat.finditer(text):
                # Extra guard for "C" (avoid "Option C", "Grade C", "Section C", "Part C", "Class C")
                if meta["canonical"] == "C":
                    prefix = text[max(0, m.start() - 12) : m.start()].lower()
                    if re.search(r"\b(?:option|grade|section|part|class|series|type)\s+$", prefix):
                        continue
                # Extra guard for "Go" (avoid "Go to", "Go for", "Go live", etc.)
                if meta["canonical"] == "Go":
                    suffix = text[m.end() : m.end() + 20]
                    if _GO_VERB_FOLLOWERS.match(suffix):
                        continue
                return m.group(0)

        return None

    def extract(self, tags_and_skills: str | None, description_clean: str | None) -> list[SkillMatch]:
        """Extract deduplicated canonical skills from tagsAndSkills and cleaned description."""
        tags_text = (tags_and_skills or "").strip()
        desc_text = (description_clean or "").strip()

        results: list[SkillMatch] = []
        for meta in self.skills_meta:
            tag_hit = self._match_in_text(tags_text, meta, is_tags=True)
            desc_hit = self._match_in_text(desc_text, meta, is_tags=False)

            if tag_hit and desc_hit:
                matched_in = "tagsAndSkills+jobDescription"
                evidence = f"tag:{tag_hit}; desc:{desc_hit}"
            elif tag_hit:
                matched_in = "tagsAndSkills"
                evidence = f"tag:{tag_hit}"
            elif desc_hit:
                matched_in = "jobDescription"
                evidence = f"desc:{desc_hit}"
            else:
                continue

            results.append(
                SkillMatch(
                    canonical_skill=meta["canonical"],
                    category=meta["category"],
                    matched_in=matched_in,
                    evidence=evidence,
                )
            )
        return results
