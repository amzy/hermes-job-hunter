from __future__ import annotations
import json
import os
import urllib.request

token = os.environ["TELEGRAM_BOT_TOKEN"]
url = os.environ["TELEGRAM_WEBHOOK_URL"]
secret = os.environ["TELEGRAM_WEBHOOK_SECRET"]
payload = json.dumps({
    "url": url,
    "secret_token": secret,
    "allowed_updates": ["callback_query", "message"]
}).encode()
request = urllib.request.Request(
    f"https://api.telegram.org/bot{token}/setWebhook",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(request, timeout=20) as response:
    result = json.loads(response.read())
if not result.get("ok"):
    raise SystemExit("Telegram setWebhook failed")
print("Telegram webhook registered.")
