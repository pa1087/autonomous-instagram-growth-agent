# Autonomous Instagram Growth Agent

A free-first, GitHub Actions-powered Instagram publishing project. The first content series is a library of original reflections inspired by themes in *Ikigai* (purpose, craft, community, balance). It does **not** reproduce passages or present invented wording as direct book quotations.

## Current implementation

- Instagram-only authentication using **Business Login for Instagram**; no Facebook account or Facebook Page is required for this API flow.
- Daily Ikigai post at 9:00 AM and Mahabharata Reel at 9:30 AM America/New_York, using GitHub's IANA timezone-aware cron schedules.
- A Python runner verifies the local Eastern Time window and prevents duplicate posts on the same date.
- A curated library of 35 original reflections.
- Pillow renders 1080×1350 JPEG quote cards.
- Generated JPEG and MP4 assets are committed to this public repository before Instagram fetches their public raw URLs.
- Mahabharata Reels use eSpeak NG for two distinct offline character voices (Arjuna asks; Krishna responds), mixed with the existing flute track by FFmpeg. This is synthetic system speech, not realistic voice cloning or AI character animation.
- The Reel renderer creates a 15-second 9:16 video with a slow camera push-in; the current artwork remains a designed quote card rather than generated cinematic character footage.
- Publishing uses Instagram's media-container and `media_publish` endpoints on Meta's `graph.facebook.com` Graph API host for Instagram Unified Login.
- Published media IDs and dates are recorded in `content/published.json`.
- Manual workflow dispatch supports a safe `preview` mode and a `publish` mode.
- The `Media & Config Quality` workflow validates content JSON, workflow YAML, generated image/video dimensions and media streams on pull requests and pushes to `main`.
- A normal push to `main` does **not** publish to Instagram; publishing is limited to schedules, explicit workflow dispatch, and the two configured repository-dispatch events.

## Jellykit media and developer workflow

Jellykit is an optional browser-local editing and inspection toolkit, not a runtime dependency or a GitHub integration. Use it before committing approved media; GitHub Actions performs repeatable validation inside this repository.

See [Jellykit + Instagram publishing workflow](docs/JELLYKIT_INSTAGRAM_WORKFLOW.md) for the browser tools, safe editing sequence, privacy cautions and automated checks.

Useful browser tools:
- [Crop Video](https://jellykit.net/tools/video-crop/) — crop to 9:16 for Reels or 4:5 for feed cards.
- [Compress Video](https://jellykit.net/tools/video-compress/) — reduce file size; re-encode WebM to MP4 before Instagram publishing.
- [Trim Audio](https://jellykit.net/tools/audio-trimmer/) — edit original or properly licensed audio.
- [YAML Formatter](https://jellykit.net/tools/yaml-formatter/) — inspect workflow YAML.
- [Cron Expression Helper](https://jellykit.net/tools/cron-helper/) — review cron timing.

Jellykit's privacy statements are provider claims, not an independent security audit. Never paste tokens, passwords, private keys, app secrets or confidential media into a third-party tool.

## Instagram account and Meta app setup

The account must be a **Creator** or **Business** professional account. The Instagram Login API does not require a Facebook Page to be linked. A Meta developer app is still required because Meta operates the official Instagram API.

1. Open [Meta for Developers](https://developers.facebook.com/) and create an app.
2. Add the **Instagram** product and choose **API setup with Instagram Login** / **Business Login for Instagram**.
3. Configure Business Login settings and the requested permissions:
   - `instagram_business_basic`
   - `instagram_business_content_publish`
4. Add your Instagram professional account to the app as a tester if the app is in Development mode, then accept the tester invitation in Instagram.
5. Use the app's Instagram API setup flow to authorize the account and generate an Instagram User access token. Record the Instagram-scoped user ID shown by the setup flow.
6. Use a **long-lived** Instagram User access token for the scheduled publisher. Meta documents long-lived tokens as valid for 60 days; refresh before expiry. Never share the app secret or token in chat or commit them to this repository.

Official documentation:
- [Instagram API with Instagram Login](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login)
- [Business Login for Instagram and token exchange/refresh](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/business-login)
- [Content Publishing](https://developers.facebook.com/documentation/instagram-platform/content-publishing)

## GitHub setup

1. Open **Settings → Actions → General → Workflow permissions** and enable **Read and write permissions**. The publishing workflow commits generated media and publishing history.
2. Add repository secrets under **Settings → Secrets and variables → Actions → Secrets**:
   - `IG_USER_ID`: Instagram-scoped user ID from the Instagram Login setup.
   - `IG_ACCESS_TOKEN`: long-lived Instagram User access token with `instagram_business_basic` and `instagram_business_content_publish`.
3. Optional repository variable:
   - `INSTAGRAM_API_VERSION`: defaults to `v27.0`; update it when Meta releases a newer supported version.
4. Open **Actions → Daily Instagram Post → Run workflow** and choose `preview` first. This generates a preview without publishing or requiring Instagram credentials.
5. Choose `publish` only when you intend to publish and the Instagram app, account, permissions and secrets are configured.

## Schedule and free-tier notes

- Ikigai post: 9:00 AM America/New_York.
- Mahabharata Reel: 9:30 AM America/New_York.
- Each schedule uses the `America/New_York` timezone, so it follows daylight saving time.
- Scheduled runs tolerate up to 120 minutes of GitHub queue delay and skip events that arrive before or too long after their intended slot.
- GitHub Actions scheduled jobs are best-effort and can be delayed; exact-minute publishing is not guaranteed.
- The project uses free/open-source Python packages, FFmpeg and eSpeak NG on GitHub Actions runners within the repository's included usage limits. It does not call paid AI APIs, paid TTS services, paid hosting or paid video-generation services.
- Generated media is stored in the public repository so Instagram can fetch it. Do not place private content in this public repository.
- GitHub Actions minutes/storage and Meta API availability are subject to their respective free-tier terms and limits.
- Instagram long-lived access tokens expire after 60 days unless refreshed. Refresh the token before expiry and replace the `IG_ACCESS_TOKEN` repository secret with the refreshed value.

## Local development

```bash
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m agent.daily_post --preview
python scripts/preflight.py
```

## What this version does not automate

The agent generates and publishes the daily Ikigai image post and a separate Mahabharata Reel with embedded background music. It does not automatically send cold DMs, follow/unfollow accounts, post comments, negotiate sponsorships, or guarantee follower growth. Those activities have platform restrictions and require separate supported integrations and careful safeguards.

## Secrets

Never commit Instagram passwords, access tokens, app secrets, or other credentials. Use GitHub Actions repository secrets only.
