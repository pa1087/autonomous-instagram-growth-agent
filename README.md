# Autonomous Instagram Growth Agent

A free-first, GitHub Actions-powered Instagram publishing project. The first content series is a library of original reflections inspired by themes in *Ikigai* (purpose, craft, community, balance). It does **not** reproduce passages or present invented wording as direct book quotations.

## Current implementation

- Daily GitHub Actions schedule targeting 8:15 AM Eastern (two UTC cron triggers account for daylight saving time).
- A Python runner verifies the local Eastern Time window and prevents duplicate posts on the same date.
- A curated library of 35 original reflections.
- Pillow renders 1080×1350 JPEG quote cards.
- The generated JPEG is committed to this public repository before Meta fetches its public raw URL.
- Instagram publishing uses Meta's two-step media-container and publish flow.
- Published media IDs and dates are recorded in `content/published.json`.
- Manual workflow dispatch supports a safe `preview` mode and a `publish` mode.

## Account and API requirements

This repository does not create, own, or log in to an Instagram account. The account owner must create or convert an account to **Creator** or **Business**, create a Meta developer app, authorize it, and provide the required credentials as GitHub Actions secrets.

The current code uses the Graph API Facebook Login host (`graph.facebook.com`). The app must be configured for a compatible Instagram professional-account publishing flow and permissions. Meta also offers an Instagram Login flow with different hostnames and permission names; do not mix tokens/permissions between login types. Consult Meta's current official documentation:
- [Instagram Platform — Content Publishing](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/content-publishing/)
- [Instagram Platform documentation](https://developers.facebook.com/docs/instagram-platform/)

## GitHub setup

1. Open **Settings → Actions → General → Workflow permissions** and enable **Read and write permissions**.
2. Add repository secrets under **Settings → Secrets and variables → Actions → Secrets**:
   - `IG_USER_ID`: Instagram professional account ID for the chosen API login flow.
   - `IG_ACCESS_TOKEN`: valid access token with the matching publishing permission.
3. Optional repository variable:
   - `META_GRAPH_API_VERSION`: defaults to `v26.0` (check Meta's changelog for the currently supported version).
4. Open **Actions → Daily Instagram Post → Run workflow** and choose `preview` first. This generates a preview without publishing or requiring Instagram credentials.
5. Choose `publish` only after the Meta app, account, permissions, and secrets are configured.

## Schedule and free-tier notes

- Schedule target: 8:15 AM America/New_York.
- GitHub Actions scheduled jobs are best-effort and can be delayed; exact-minute publishing is not guaranteed.
- The project uses free/open-source Python packages and GitHub Actions within the repository's included usage limits. It does not call a paid AI API.
- The generated image is stored in the public repository so Meta can fetch it. Do not place private content in this public repository.
- GitHub Actions minutes/storage and Meta API availability are subject to their respective free-tier terms and limits.

## Local development

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m agent.daily_post --preview
```

## What this version does not automate

This first version only generates and publishes the daily image post. It does not automatically send cold DMs, follow/unfollow accounts, post comments, negotiate sponsorships, or guarantee follower growth. Those activities have platform restrictions and require separate supported integrations and careful safeguards.

## Secrets

Never commit Instagram passwords, access tokens, app secrets, or other credentials. Use GitHub Actions repository secrets only.
