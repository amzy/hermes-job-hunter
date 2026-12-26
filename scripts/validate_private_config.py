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
    ai_config = load_json(root / "config" / "ai_models.json")
    profile = candidate.get("profile", {})
    if not profile.get("target_titles"):
        raise SystemExit("candidate profile must contain at least one target title")
    policy = preferences.get("application_policy", {})
    if policy.get("approval_required_for_every_application", True) is not True:
        raise SystemExit("Safety check failed: approval must be required for every application")
    if policy.get("auto_submit", False) is not False:
        raise SystemExit("Safety check failed: automatic submission must remain disabled")
    providers = ai_config.get("providers")
    if not isinstance(providers, list) or not providers:
        raise SystemExit("AI config must contain at least one provider")
    names = [p.get("name") for p in providers if isinstance(p, dict)]
    if len(names) != len(providers) or len(names) != len(set(names)):
        raise SystemExit("AI provider entries must be objects with unique names")
    for provider in providers:
        if provider.get("enabled") and (
            not provider.get("base_url") or not provider.get("model") or not provider.get("api_key_env")
        ):
            raise SystemExit(f"Enabled AI provider is missing base_url/model/api_key_env: {provider.get('name')}")
    print("Private candidate, job preferences, AI provider configuration and safety checks passed.")
    print(f"AI providers configured: {len(providers)}")
    print(f"Free-tier AI processing consent: {'enabled' if ai_config.get('consent', {}).get('allow_free_tier_processing') else 'not yet granted'}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
