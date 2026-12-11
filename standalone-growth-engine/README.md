# Standalone Instagram AI Growth Engine

An independently runnable service isolated from the existing GitHub Actions publisher. This milestone adds modular content agents, a SQLite queue, a dashboard/API, timezone-aware scheduling, and an official Instagram Graph API adapter.

## Safe rollout
- Publishing is disabled by default. Set PUBLISHING_ENABLED=true only after configuring and testing the account.
- Scheduler only publishes posts explicitly placed in the scheduled state and whose time has arrived.
- No automated likes, follows, scraping, unsolicited DMs, or mass comments.
- Media must be available at a public HTTPS URL that Instagram can fetch.
- Existing publishing workflows and files are not modified.

## Run locally
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload

Dashboard: http://127.0.0.1:8000 · API docs: http://127.0.0.1:8000/docs

## First milestone
The baseline agents create a structured topic brief, idea, caption, hashtags, and quality report. They do not claim live trend research or LLM reasoning; external research and model providers are intentionally pluggable follow-up integrations.

## API
GET /health · GET /api/dashboard · GET /api/posts · POST /api/agents/run · POST /api/posts/{id}/schedule · POST /api/posts/{id}/publish-now

Tests: python -m unittest discover -s tests -v
