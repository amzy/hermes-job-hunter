# Telegram approval bot setup

## Architecture

1. GitHub Actions runs job discovery on the twice-daily schedule.
2. The job pipeline sends matching job cards using the Telegram Bot API.
3. Inline button callback requests go to a Cloudflare Worker webhook.
4. The Worker verifies Telegram's webhook secret, checks the sender's numeric Telegram user ID, validates a truncated HMAC signature over the opaque job ID and decision, and dispatches the dedicated GitHub approval workflow.
5. The workflow checks the sender ID again.

The Worker is required because GitHub Actions is not an always-on webhook server. Do not expose a bot token in the public repository.

## A. Create a Telegram bot

1. In Telegram, open the verified **@BotFather** account.
2. Send `/newbot`, choose a display name and a unique username.
3. Save the bot token privately. Do not commit it or paste it into chat.
4. Open the bot chat and send `/start`.
5. Obtain your numeric Telegram user ID using a trusted user-ID bot or Telegram's account tooling. Configure that exact numeric ID below. The bot is locked to this one ID.

## B. Create Cloudflare Worker

1. Sign in to Cloudflare and open Workers & Pages.
2. Create a Worker named `hermes-telegram-approval`.
3. Deploy the contents of `workers/telegram-approval/src/index.js` as the Worker entry point. The included `wrangler.toml` can also be used with Wrangler CLI.
4. Note the Worker URL, for example `https://hermes-telegram-approval.<your-subdomain>.workers.dev`.
5. In the Worker settings, add these encrypted secrets:
   - `TELEGRAM_BOT_TOKEN`: token from BotFather
   - `TELEGRAM_ALLOWED_USER_ID`: your numeric Telegram user ID
   - `TELEGRAM_CALLBACK_SECRET`: random high-entropy secret shared with GitHub Actions
   - `TELEGRAM_WEBHOOK_SECRET`: random high-entropy Telegram webhook secret
   - `GITHUB_DISPATCH_TOKEN`: fine-grained GitHub token for this public repo, with **Actions: Read and write** only
6. Use the Worker's route `/telegram/webhook`.

Generate separate random secrets locally (do not reuse the bot token):
```bash
openssl rand -hex 32
openssl rand -hex 32
```
Use one value for `TELEGRAM_CALLBACK_SECRET`, the other for `TELEGRAM_WEBHOOK_SECRET`.

## C. Register Telegram webhook

Run locally in a trusted terminal. Set environment variables locally; do not paste values into source code or commit them.

```bash
export TELEGRAM_BOT_TOKEN='your-bot-token'
export TELEGRAM_WEBHOOK_URL='https://YOUR-WORKER.workers.dev/telegram/webhook'
export TELEGRAM_WEBHOOK_SECRET='the-webhook-secret'
python scripts/set_telegram_webhook.py
```

The Worker validates Telegram's `X-Telegram-Bot-Api-Secret-Token` header.

## D. Configure public repository Actions secrets

In `amzy/hermes-job-hunter` → Settings → Secrets and variables → Actions, add:

| Secret | Value |
|---|---|
| `TELEGRAM_BOT_TOKEN` | BotFather token |
| `TELEGRAM_CHAT_ID` | Your private Telegram chat ID (usually obtained from the bot's incoming `/start` update) |
| `TELEGRAM_CALLBACK_SECRET` | Same value configured in Worker |
| `TELEGRAM_ALLOWED_USER_ID` | Same numeric Telegram user ID |
| `PRIVATE_REPO_TOKEN` | Fine-grained token scoped only to the private data repo; Contents read initially |

The Worker also needs a separate fine-grained token scoped only to the public repo with Actions: Read and write. Keep this token only in Cloudflare Worker secrets, not in GitHub Actions.

## E. Test

1. Send `/start` to your new bot.
2. In GitHub → Actions → Telegram Bot Test → Run workflow, trigger the test.
3. You should receive a clearly labelled test job card with Approve and Reject buttons.
4. Pressing either button should trigger the Telegram Job Approval workflow.
5. Check the workflow run. The current version validates the decision and sender; it does not yet create an application or submit anything.

## Security and operational notes

- Protect the public repository's `main` branch with required pull requests and reviews before adding secrets.
- Do not allow untrusted pull-request workflows to access secrets.
- The Telegram callback contains only an opaque job ID, decision, and HMAC; never include CV data or contact details in callback data.
- The bot is restricted by numeric Telegram user ID, not username (usernames can change).
- Job approval means **prepare an application pack only**. A separate future confirmation must be required before any application submission.
- The test workflow uses a clearly labelled synthetic job and is not a real vacancy.
- Do not use automated access that violates job-board terms, rate limits, or robots restrictions.
