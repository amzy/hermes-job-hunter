# Hermes Job Hunter
Public automation code for a private, approval-first job discovery assistant.

## Two-repository design
- This repository: scheduled GitHub Actions, discovery/matching orchestration, validation and non-sensitive code.
- amzy/hermes-job-hunter-private: candidate profile, preferences, private job history, generated resumes and application approvals.

The workflow reads the private repository using the PRIVATE_REPO_TOKEN Actions secret. Never commit candidate data or generated documents here.

## Setup
1. In the private repository, copy config/candidate.example.json to config/candidate.json and config/preferences.example.json to config/preferences.json. Fill only verified CV/contact information.
2. Create a fine-grained PAT scoped only to amzy/hermes-job-hunter-private with Contents: Read. Add it here as Settings > Secrets and variables > Actions > PRIVATE_REPO_TOKEN.
3. Add GROQ_API_KEY and/or GEMINI_API_KEY as Actions secrets only when those provider integrations are implemented.
4. Enable Actions. Schedule is 09:00 and 18:00 India time; manual dispatch is also available.

## Safety
Every application requires explicit human approval. Automatic submission is disabled. Never expose secrets to fork workflows, print candidate data in logs, or use prohibited scraping. Live source adapters and AI resume generation are not yet enabled in this foundation.


## Telegram approval bot (implementation foundation)

Interactive Telegram approvals use a small Cloudflare Worker webhook. GitHub Actions scheduled jobs send Telegram messages; button callbacks are authenticated by a shared HMAC signature, restricted to one Telegram numeric user ID, and dispatched to a dedicated workflow. The Cloudflare Worker is necessary because scheduled GitHub Actions runners are not an always-on webhook server.

### Required setup
See [docs/telegram-setup.md](docs/telegram-setup.md). Never paste bot tokens or access tokens into chat, issues, commits, or workflow files.

### Current implementation boundary
- Telegram message sender, signed inline buttons, Cloudflare webhook receiver, and workflow-dispatch validation are implemented.
- The approval workflow currently validates and records the event in its run log; it does not yet persist a private job ledger, generate a resume, or submit an application.
- The scheduled job discovery engine and live company/Naukri/Indeed adapters are not yet implemented.
- Approval is deliberately split into two stages: approve a job to prepare an application pack, then separately confirm any submission. Automatic submission remains disabled.


## Configurable AI resume generation

The private repository now contains `config/ai_models.json`. Gemini is the configured primary and Groq the fallback; OpenRouter, Mistral, SambaNova, NVIDIA and a custom OpenAI-compatible endpoint are available as disabled provider slots. Change model IDs, endpoints, priorities and enabled flags in that private file without changing Python code.

Provider API keys belong in the public repository's Actions secrets (for example `GEMINI_API_KEY` and `GROQ_API_KEY`), never in JSON or commits. See [AI provider setup](docs/ai-providers.md).

The provider adapter and private application-pack generator are implemented. Generation is deliberately blocked by the private config's `consent.allow_free_tier_processing=false` until you review and explicitly enable the provider data-use policy. The generator removes direct contact fields from the model prompt, writes outputs only under the private workspace, and marks every pack for human review. It does not submit applications. Scheduled discovery and Telegram approval are not yet wired to this generator.
