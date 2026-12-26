from __future__ import annotations
import argparse
import json
from pathlib import Path

def load_json(path: Path) -> dict:
    if not path.is_file():
        raise SystemExit(f"Missing required private file: {path.name}")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"{path.name} must contain a JSON object")
    return value

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root", required=True, type=Path)
    root = parser.parse_args().private_root
    candidate = load_json(root / "config" / "candidate.json")
    preferences = load_json(root / "config" / "preferences.json")
    profile = candidate.get("profile", {})
    if not profile.get("target_titles"):
        raise SystemExit("candidate profile must contain at least one target title")
    policy = preferences.get("application_policy", {})
    if policy.get("approval_required_for_every_application", True) is not True:
        raise SystemExit("Safety check failed: approval must be required for every application")
    if policy.get("auto_submit", False) is not False:
        raise SystemExit("Safety check failed: automatic submission must remain disabled")
    print("Private configuration passed validation and safety checks.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
