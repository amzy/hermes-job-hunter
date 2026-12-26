from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.request


def api(method: str, payload: dict) -> dict:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            result = json.loads(response.read())
    except urllib.error.HTTPError as exc:
        raise SystemExit(f"Telegram API returned HTTP {exc.code}") from exc
    if not result.get("ok"):
        raise SystemExit("Telegram API rejected the message")
    return result["result"]


def signature(job_id: str, decision: str, secret: str) -> str:
    message = f"{job_id}:{decision}".encode()
    digest = hmac.new(secret.encode(), message, hashlib.sha256).digest()[:12]
    import base64
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--job-json", required=True, help="Path to one job JSON file")
    args = parser.parse_args()
    with open(args.job_json, encoding="utf-8") as file:
        job = json.load(file)

    job_id = str(job["id"])
    if not job_id.isalnum() or len(job_id) > 16:
        raise SystemExit("Job id must be 1-16 alphanumeric characters")
    secret = os.environ["TELEGRAM_CALLBACK_SECRET"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    rows = []
    for label, decision in [("Approve job", "approve"), ("Reject", "reject")]:
        token = signature(job_id, decision, secret)
        rows.append([{"text": label, "callback_data": f"j:{job_id}:{decision[0]}:{token}"}])
    rows.append([{"text": "Open job details", "url": job["url"]}])

    text = (
        f"🧭 <b>Hermes — New matching job</b>\n\n"
        f"<b>{job['title']}</b>\n"
        f"Company: {job['company']}\n"
        f"Location: {job.get('location', 'Not specified')}\n"
        f"Match: {int(job.get('match_score', 0))}%\n"
        f"Key skills: {', '.join(job.get('matched_skills', [])[:8])}\n\n"
        f"<i>Approving means prepare an application pack only. A separate confirmation is required before submission.</i>"
    )
    api("sendMessage", {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
        "reply_markup": {"inline_keyboard": rows},
    })
    print(f"Telegram notification sent for job {job_id}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
