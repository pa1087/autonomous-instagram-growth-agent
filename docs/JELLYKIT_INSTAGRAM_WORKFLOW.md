# Jellykit + Instagram publishing workflow

Jellykit is a browser-local utility collection, not an API or GitHub Action dependency. The repository does not call Jellykit from Python or GitHub Actions. Use Jellykit interactively for optional editing; use this repository's own tools and CI checks for repeatable automation.

## Browser editing (optional, before committing media)

1. Keep an untouched source copy outside the repository.
2. For a vertical Reel, use [Crop Video](https://jellykit.net/tools/video-crop/) and choose 9:16. For a feed quote card, retain 4:5.
3. Use [Compress Video](https://jellykit.net/tools/video-compress/) only when useful. It may export WebM (or MP4 in Safari); Instagram publishing in this repository expects an MP4 URL, so re-encode WebM to MP4 with FFmpeg before staging.
4. Use [Trim Audio](https://jellykit.net/tools/audio-trimmer/) for permitted/original audio edits. Do not use copyrighted music unless you have the necessary rights or Instagram has authorized the track for the account.
5. Inspect the result and save it locally. Add approved assets under `assets/published/` only after checking that they contain no private or unlicensed material.

Jellykit describes these tools as running in the browser without uploading files. That is the provider's claim, not an independent security audit. Never paste Instagram tokens, passwords, app secrets, private keys, or confidential client media into a third-party tool.

## Developer utilities (optional)

- [YAML Formatter](https://jellykit.net/tools/yaml-formatter/) — inspect workflow YAML before a commit.
- [Cron Expression Helper](https://jellykit.net/tools/cron-helper/) — reason about cron expressions and upcoming times.
- [Diff Checker](https://jellykit.net/tools/diff-checker/) — inspect changes before a PR.
- [.env Validator](https://jellykit.net/tools/env-validator/) — use dummy/sample values only; never paste real secrets.

These browser tools help a person inspect files. They do not authenticate to GitHub, modify this repository, or run in CI.

## Automated GitHub Actions checks

The `Media & Config Quality` workflow runs on pull requests, pushes to `main`, and manual dispatch. It:

- parses the content JSON files;
- parses GitHub Actions YAML;
- runs the existing unit tests;
- checks generated JPEG dimensions (4:5 feed or 9:16 Reel);
- checks MP4 streams with FFprobe (H.264 video, portrait 9:16, reasonable duration, and optional AAC audio).

The checks do not access Instagram credentials and never publish content.

## Publishing safety

The `Daily Instagram Post` workflow remains responsible for scheduled and explicitly dispatched publishing. A plain push to `main` must not publish to Instagram. Use `workflow_dispatch` with `preview` to inspect output, and select `publish` or the relevant Reel test mode only when you intend to post.

Generated media is hosted from this public repository so Meta can fetch its URL. Do not commit private content. Instagram credentials belong only in GitHub Actions secrets.
