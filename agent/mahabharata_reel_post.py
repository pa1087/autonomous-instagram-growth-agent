"""Generate and publish a Mahabharata quote Reel with matching Instagram-library music."""
import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .content_engine import choose_post, load_content, load_history, save_history
from .reel_generator import render_reel
from .reel_publisher import publish_reel

ROOT = Path(__file__).resolve().parents[1]
TZ = os.getenv("POSTING_TIMEZONE", "America/New_York")
CONTENT_FILE = ROOT / "content" / "mahabharata.json"
ASSET_DIR = ROOT / "assets" / "published"
SLOT = "mahabharata"


def commit_and_push(paths, message):
    subprocess.run(["git", "config", "user.name", "instagram-growth-agent"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", *[str(Path(p).relative_to(ROOT)) for p in paths]], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    subprocess.run(["git", "push"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not os.getenv("GITHUB_REPOSITORY"):
        raise RuntimeError("GITHUB_REPOSITORY is required.")
    if not os.getenv("IG_USER_ID") or not os.getenv("IG_ACCESS_TOKEN"):
        raise RuntimeError("Missing Instagram GitHub Actions secrets.")

    now = datetime.now(ZoneInfo(TZ))
    if not args.force and now.hour != 9:
        print(f"Outside 9:30 AM Eastern posting hour ({now.isoformat()}); skipping this DST-alternate cron.")
        return
    date_key = now.date().isoformat()
    history = load_history()
    if not args.force and any(
        item.get("date") == date_key and item.get("slot") == SLOT
        for item in history
    ):
        print(f"Already published {SLOT} slot for {date_key}; skipping.")
        return

    posts = load_content(CONTENT_FILE)
    post = choose_post(items=posts, history=history)
    stamp = now.strftime("%Y%m%d-%H%M%S")
    image_path = ASSET_DIR / f"mahabharata-reel-{stamp}.jpg"
    video_path = ASSET_DIR / f"mahabharata-reel-{stamp}.mp4"
    render_reel(post, video_path)

    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.getenv("GITHUB_REF_NAME", "main")
    commit_and_push([image_path, video_path], "Add generated Mahabharata Reel asset")
    video_url = f"https://raw.githubusercontent.com/{repo}/{branch}/assets/published/{video_path.name}"
    caption = (
        f'{post["text"]}\n\n{post["attribution"]}\n\n'
        "English paraphrase inspired by the Mahabharata; not a verbatim translation.\n\n"
        "#Mahabharata #BhagavadGita #IndianWisdom #LifeLessons #DailyWisdom"
    )
    configured_audio_id = os.getenv("MAHABHARATA_AUDIO_ID") or None
    media_id, track, track_count = publish_reel(
        video_url,
        caption,
        search_query=None if configured_audio_id else "Mahabharat",
        audio_id=configured_audio_id,
    )
    save_history({
        "date": date_key,
        "slot": SLOT,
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
    commit_and_push([ROOT / "content" / "published.json"], "Record published Mahabharata Reel")
    print(json.dumps({
        "published": True,
        "media_id": media_id,
        "quote": post["text"],
        "audio_title": track.get("title"),
        "audio_artist": track.get("display_artist"),
        "matching_catalog_results": track_count,
    }, indent=2))


if __name__ == "__main__":
    main()
