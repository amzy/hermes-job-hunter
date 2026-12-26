from __future__ import annotations
import argparse
import json
from pathlib import Path

def main() -> int:
    parser = argparse.ArgumentParser(description="Hermes Job Hunter orchestration")
    parser.add_argument("--private-root", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    candidate_path = args.private_root / "config" / "candidate.json"
    preferences_path = args.private_root / "config" / "preferences.json"
    if not candidate_path.exists() or not preferences_path.exists():
        raise SystemExit("Private config missing. Copy both example JSON files to their live filenames.")
    candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
    preferences = json.loads(preferences_path.read_text(encoding="utf-8"))
    titles = candidate.get("profile", {}).get("target_titles", [])
    locations = preferences.get("locations", {})
    sources = preferences.get("sources", [])
    policy = preferences.get("application_policy", {})
    # Do not print names, contact details, CV text, or private configuration.
    print("Hermes private configuration loaded.")
    print(f"Target role count: {len(titles)}")
    print(f"Configured source count: {len(sources)}")
    print(f"India search enabled: {'India' in locations.get('countries', [])}")
    print(f"Worldwide remote enabled: {bool(locations.get('remote_worldwide'))}")
    print(f"Approval required: {bool(policy.get('approval_required_for_every_application', True))}")
    print("Automatic submission: disabled")
    if args.dry_run:
        print("Dry run complete. Live job-source adapters and AI resume generation are not enabled yet.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
