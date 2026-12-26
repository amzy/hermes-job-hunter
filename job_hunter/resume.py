from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ai import generate_json


SYSTEM_PROMPT = """You are Hermes Job Hunter's evidence-grounded senior technical recruiter and ATS resume editor.
Return ONLY one valid JSON object with keys: match_score, match_summary, matched_requirements,
missing_requirements, resume_markdown, cover_letter, factual_warnings.
Rules:
- Use only facts present in the supplied candidate profile and source CV.
- Never invent employers, dates, titles, years, degrees, technologies, metrics, responsibilities,
  certifications, achievements, or contact details.
- Do not convert a job requirement into a candidate skill unless the CV explicitly supports it.
- Preserve employment chronology and factual meaning. You may rewrite wording for clarity and relevance.
- If a required skill is absent from the evidence, list it as missing; do not add it to the resume.
- Do not add a skill merely because it appears in the job description.
- Keep resume ATS-friendly: plain Markdown, conventional headings, no tables, columns, icons,
  graphics, skill bars, or keyword stuffing.
- Keep resume concise and tailored to this specific role.
- match_score must be an integer from 0 to 100 based on evidence, not optimism.
- Include factual_warnings for any ambiguous or unverified claim.
- The output must be valid JSON; escape newlines inside JSON strings.
"""


def generate_application_pack(private_root: Path, job_description: str) -> tuple[dict[str, Any], str]:
    if len(job_description.strip()) < 300:
        raise ValueError("Job description is too short; provide at least 300 characters.")

    candidate_path = private_root / "config" / "candidate.json"
    source_path = private_root / "docs" / "source_resume.md"
    if not candidate_path.is_file() or not source_path.is_file():
        raise FileNotFoundError("Private candidate.json or source_resume.md is missing.")

    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    profile = candidate.get("profile", {})
    # Do not send direct contact identifiers to the model; render those locally from the CV.
    safe_profile = dict(profile)
    safe_profile.pop("contact", None)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": json.dumps(
                {
                    "candidate_profile": safe_profile,
                    "source_cv": source_path.read_text(encoding="utf-8"),
                    "job_description": job_description,
                    "task": "Assess fit and create a job-specific resume and cover letter.",
                },
                ensure_ascii=False,
            ),
        },
    ]
    result, provider = generate_json(private_root, messages)
    required = {
        "match_score", "match_summary", "matched_requirements", "missing_requirements",
        "resume_markdown", "cover_letter", "factual_warnings",
    }
    missing = required.difference(result)
    if missing:
        raise ValueError("AI output is missing required fields: " + ", ".join(sorted(missing)))
    score = result["match_score"]
    if not isinstance(score, int) or not 0 <= score <= 100:
        raise ValueError("AI match_score must be an integer between 0 and 100.")
    if not isinstance(result["resume_markdown"], str) or not result["resume_markdown"].strip():
        raise ValueError("AI returned an empty resume.")
    result["provider_used"] = provider
    result["human_review_required"] = True
    result["submission_authorized"] = False
    return result, provider
