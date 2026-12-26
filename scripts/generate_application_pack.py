from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from job_hunter.resume import generate_application_pack


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a private, JD-tailored Hermes application pack.")
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--job-description", required=True, type=Path)
    parser.add_argument("--job-id", required=True)
    args = parser.parse_args()

    jd = args.job_description.read_text(encoding="utf-8")
    pack, provider = generate_application_pack(args.private_root, jd)
    out_dir = args.private_root / "applications" / args.job_id
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "application_pack.json").write_text(
        json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (out_dir / "tailored_resume.md").write_text(pack["resume_markdown"], encoding="utf-8")
    (out_dir / "cover_letter.md").write_text(pack["cover_letter"], encoding="utf-8")
    (out_dir / "job_description.txt").write_text(jd, encoding="utf-8")
    print(f"Application pack generated with provider: {provider}")
    print(f"Match score: {pack['match_score']}/100")
    print("Human review required. No application was submitted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
