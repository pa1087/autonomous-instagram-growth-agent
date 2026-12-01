# Autonomous Instagram Growth Agent

A free-first, GitHub Actions-powered Instagram publishing project. The first content series is original reflections inspired by themes in *Ikigai* (purpose, craft, community, balance). It does **not** reproduce passages or present invented wording as a direct book quotation.

## What it does

- Runs on a daily schedule and checks the current time in `America/New_York`.
- Selects one unused original reflection from `content/ikigai.json`.
- Renders a 1080×1350 quote card with Pillow.
- Publishes the image through Meta's Instagram Graph API for an authorized Instagram **Professional** account.
- Records published items in `content/published.json` and commits the generated image and state back to this repository.
- Includes a manual workflow dispatch for testing.

## Important constraints

- This repository does not create or own an Instagram account. The account owner must create/convert the account to Creator or Business and authorize Meta API access.
- Never put Instagram passwords or access tokens in source code. Use GitHub Actions repository secrets.
- Publishing requires a publicly reachable `image_url`; the workflow commits the generated image to this public repository before asking Meta to fetch it.
- GitHub scheduled workflows are best-effort and can be delayed. The workflow checks Eastern Time and avoids publishing outside 8–9 AM ET, but exact-minute delivery is not guaranteed.
- The workflow is free within GitHub Actions usage limits and Meta's free API access. Third-party AI/image APIs are not used.
- Brand outreach, comments, and follower growth are not automated by this initial version. Instagram restricts messaging and engagement automation; add only supported, permissioned workflows later.

## Setup

1. In Meta for Developers, create an app and configure the Instagram API for a professional account. Follow Meta's current official setup instructions and obtain the Instagram professional account ID and an access token with the required publishing permission.
2. In GitHub, open **Settings → Secrets and variables → Actions → New repository secret** and add:
   - `IG_USER_ID`: Instagram professional account ID.
   - `IG_ACCESS_TOKEN`: authorized access token.
3. Optional repository variable:
   - `META_GRAPH_API_VERSION`: supported Graph API version (default in code is configurable; check Meta's current docs before changing).
4. Ensure Actions are enabled and the workflow has **Read and write permissions** under Settings → Actions → General → Workflow permissions.
5. Run **Actions → Daily Instagram Post → Run workflow** with `force=true` for a manual test. Manual tests publish immediately; only do this after secrets are configured.
6. The scheduled workflow has UTC triggers for both daylight-saving offsets and publishes only when local Eastern Time is within the 8 AM hour.

## Local development

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m agent.daily_post --preview
```

## Configuration

- `POSTING_TIMEZONE` defaults to `America/New_York`.
- `POSTING_HOUR` defaults to `8`.
- `META_GRAPH_API_VERSION` defaults to `v22.0`; confirm the currently supported version in Meta's documentation.
- `PUBLIC_ASSET_BASE_URL` defaults to this repo's raw GitHub URL and is set in the workflow.

## Safety / reliability

The workflow is idempotent by date: it will not publish a second post on the same Eastern calendar date unless manually forced. It will fail closed if credentials are missing, API calls fail, or the time window is wrong. Token expiry and Meta app permission changes require owner maintenance.
