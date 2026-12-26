# AI model configuration

Hermes uses a provider-neutral OpenAI-compatible Chat Completions adapter. Provider order and model IDs live in the **private** repository at `config/ai_models.json`; provider keys live only in GitHub Actions Secrets.

## Supported configuration

Any provider exposing `POST {base_url}/chat/completions` with an OpenAI-compatible response can be added by editing the private JSON config. This includes Gemini's compatibility endpoint, Groq, OpenRouter, Mistral, SambaNova, NVIDIA NIM, Cloudflare Workers AI (account-specific URL), and compatible self-hosted endpoints. No Python change is needed for a new compatible provider.

## Current defaults

1. Gemini is priority 10 (primary).
2. Groq is priority 20 (fallback).
3. OpenRouter is priority 30 (optional; disabled until you choose a current `:free` model).
4. Other providers are documented as add-on slots and disabled by default.

Model IDs and free quotas change. Check the provider console before changing a model. In particular, OpenRouter's free model catalogue rotates. Cerebras should not be treated as a permanent free tier unless its current account page confirms it.

## Secrets

Add only the keys for enabled providers to the public automation repository's Actions secrets:
- `GEMINI_API_KEY`
- `GROQ_API_KEY`
- `OPENROUTER_API_KEY`
- `MISTRAL_API_KEY`
- `SAMBANOVA_API_KEY`
- `NVIDIA_API_KEY`
- `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` (if you later configure Workers AI)

Never put key values in either repository. The generator never prints key values.

## Privacy gate

The default config has `consent.allow_free_tier_processing=false`. Free-tier providers can have different data retention, review, and model-improvement terms. Review the current provider policy before enabling transmission of CV-derived career history and job descriptions. Hermes omits direct phone/email/contact fields from the model prompt, but career history is still personal data.

## Generate an application pack

After enabling the privacy gate and adding at least one provider key:
```bash
python scripts/generate_application_pack.py \
  --private-root /path/to/hermes-job-hunter-private \
  --job-description /path/to/job-description.txt \
  --job-id company-role-2026-001
```

Output is written only under the private repository's `applications/<job-id>/` folder. Every pack is marked for human review; this script never submits an application.
