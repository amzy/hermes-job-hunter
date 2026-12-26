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
