from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


class AIProviderError(RuntimeError):
    pass


def load_ai_config(private_root: Path) -> dict[str, Any]:
    path = private_root / "config" / "ai_models.json"
    if not path.is_file():
        raise AIProviderError("Missing private config/config/ai_models.json")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("providers"), list):
        raise AIProviderError("AI model config must contain a providers array")
    return data


def _request(provider: dict[str, Any], messages: list[dict[str, str]], timeout: int) -> str:
    env_name = provider.get("api_key_env", "")
    api_key = os.environ.get(env_name, "") if env_name else ""
    if not api_key:
        raise AIProviderError(f"API key environment variable is missing: {env_name or 'not configured'}")

    base_url = str(provider.get("base_url", "")).rstrip("/")
    model = str(provider.get("model", "")).strip()
    if not base_url or not model:
        raise AIProviderError("Provider base_url and model are required")

    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": float(provider.get("temperature", 0.2)),
    }
    if provider.get("max_tokens"):
        payload["max_tokens"] = int(provider["max_tokens"])
    if provider.get("response_format_json", True):
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        base_url + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + api_key,
            "Content-Type": "application/json",
            "User-Agent": "Hermes-Job-Hunter/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(1200).decode("utf-8", errors="replace")
        raise AIProviderError(f"HTTP {exc.code}: {detail}") from exc
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise AIProviderError(f"Request failed: {type(exc).__name__}") from exc

    try:
        content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise AIProviderError("Provider returned an unexpected chat-completions response") from exc
    if not isinstance(content, str) or not content.strip():
        raise AIProviderError("Provider returned an empty response")
    return content.strip()


def generate_json(
    private_root: Path,
    messages: list[dict[str, str]],
    *,
    timeout: int = 90,
) -> tuple[dict[str, Any], str]:
    config = load_ai_config(private_root)
    if not config.get("consent", {}).get("allow_free_tier_processing", False):
        raise AIProviderError(
            "AI processing is disabled until config/ai_models.json sets "
            "consent.allow_free_tier_processing=true after reviewing provider data policies."
        )

    providers = sorted(
        (p for p in config["providers"] if p.get("enabled", False)),
        key=lambda p: int(p.get("priority", 100)),
    )
    failures: list[str] = []
    for provider in providers:
        name = str(provider.get("name", "unnamed"))
        try:
            content = _request(provider, messages, timeout)
            # Be tolerant of providers that wrap JSON in a Markdown fence.
            cleaned = content.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[-1]
                if cleaned.endswith("```"):
                    cleaned = cleaned[:-3].strip()
            parsed = json.loads(cleaned)
            if not isinstance(parsed, dict):
                raise AIProviderError("Model response must be a JSON object")
            return parsed, name
        except (AIProviderError, json.JSONDecodeError) as exc:
            failures.append(f"{name}: {str(exc)[:240]}")
            # Avoid hammering a provider on rate limits or transient errors.
            time.sleep(0.5)
    raise AIProviderError("All configured AI providers failed. " + " | ".join(failures))
