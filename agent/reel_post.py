"""Generate and publish one quote Reel with Meta-authorized trending audio."""
import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .content_engine import choose_post, load_history, save_history
from .reel_generator import render_reel
from .reel_publisher import publish_reel

ROOT = Path(__file__).resolve().parents[1]
TZ = os.getenv("POSTING_TIMEZONE", "America/New_York")
ASSET_DIR = ROOT / "assets" / "published"


def _commit_and_push(paths, message):
    subprocess.run(["git", "config", "user.name", "instagram-growth-agent"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", *[str(Path(p).relative_to(ROOT)) for p in paths]], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    subprocess.run(["git", "push"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not args.force:
        raise RuntimeError("This test publisher requires explicit --force.")
    if not os.getenv("GITHUB_REPOSITORY"):
        raise RuntimeError("GITHUB_REPOSITORY is required.")
    if not os.getenv("IG_USER_ID") or not os.getenv("IG_ACCESS_TOKEN"):
        raise RuntimeError("Missing Instagram GitHub Actions secrets.")

    now = datetime.now(ZoneInfo(TZ))
    history = load_history()
    post = choose_post(history=history)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    image_path = ASSET_DIR / f"reel-{stamp}.jpg"
    video_path = ASSET_DIR / f"reel-{stamp}.mp4"
    render_reel(post, video_path)

    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.getenv("GITHUB_REF_NAME", "main")
    _commit_and_push([image_path, video_path], "Add generated Instagram Reel test asset")
    video_url = f"https://raw.githubusercontent.com/{repo}/{branch}/assets/published/{video_path.name}"
    caption = (
        f'{post["text"]}\n\n'
        "A small reminder for today.\n\n"
        "#Ikigai #DailyReflection #PurposefulLiving #Mindset #PersonalGrowth"
    )
    media_id, track, track_count = publish_reel(video_url, caption)
    save_history({
        "date": now.date().isoformat(),
        "content_id": post["id"],
        "media_id": media_id,
        "media_type": "REEL",
        "audio_id": track["audio_id"],
        "audio_title": track.get("title"),
        "audio_artist": track.get("display_artist"),
        "image": f"assets/published/{image_path.name}",
        "video": f"assets/published/{video_path.name}",
        "published_at": now.isoformat(),
    })
    _commit_and_push([ROOT / "content" / "published.json"], "Record published Instagram Reel")
    print(json.dumps({
        "published": True,
        "media_id": media_id,
        "quote": post["text"],
        "audio_title": track.get("title"),
        "audio_artist": track.get("display_artist"),
        "eligible_trending_tracks_returned": track_count,
    }, indent=2))


if __name__ == "__main__":
    main()
