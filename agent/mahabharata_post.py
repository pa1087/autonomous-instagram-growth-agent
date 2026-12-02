"""Publish the daily Mahabharata reflection in its own time slot."""
import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .content_engine import choose_post, load_history, save_history, load_content
from .image_generator import render
from .instagram_publisher import publish_image

ROOT = Path(__file__).resolve().parents[1]
TZ = os.getenv("POSTING_TIMEZONE", "America/New_York")
HOUR = int(os.getenv("POSTING_HOUR", "9"))
MINUTE = int(os.getenv("POSTING_MINUTE", "30"))
SLOT = "mahabharata"
ASSET_DIR = ROOT / "assets" / "published"
CONTENT_FILE = ROOT / "content" / "mahabharata.json"


def caption_for(post):
    tags = "#Mahabharata #BhagavadGita #IndianWisdom #LifeLessons #DailyWisdom"
    return (
        f'{post["text"]}\\n\\n{post["attribution"]}\\n\\n'
        f'English paraphrase inspired by the epic; not a verbatim translation.\\n\\n{tags}'
    )


def commit_and_push(paths, message):
    subprocess.run(["git", "config", "user.name", "instagram-growth-agent"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", *[str(Path(p).relative_to(ROOT)) for p in paths]], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    subprocess.run(["git", "push"], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    now = datetime.now(ZoneInfo(TZ))
    if not args.force and not args.preview and (now.hour, now.minute) != (HOUR, MINUTE):
        print(f"Outside posting time: {now.isoformat()}; expected {HOUR:02d}:{MINUTE:02d} {TZ}")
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
    filename = f"{date_key}-{post['id']}.jpg"
    image_path = ASSET_DIR / filename
    render(post, image_path)

    if args.preview:
        print(json.dumps({"post": post, "image": str(image_path), "caption": caption_for(post)}, indent=2))
        return

    if not os.getenv("GITHUB_REPOSITORY"):
        raise RuntimeError("GITHUB_REPOSITORY is required to construct the public asset URL.")
    if not os.getenv("IG_USER_ID") or not os.getenv("IG_ACCESS_TOKEN"):
        raise RuntimeError("Missing IG_USER_ID or IG_ACCESS_TOKEN GitHub Actions secret.")

    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.getenv("GITHUB_REF_NAME", "main")
    commit_and_push([image_path], "Add daily Mahabharata Instagram image")
    image_url = f"https://raw.githubusercontent.com/{repo}/{branch}/assets/published/{filename}"
    media_id = publish_image(image_url, caption_for(post))
    save_history({
        "date": date_key,
        "slot": SLOT,
        "content_id": post["id"],
        "media_id": media_id,
        "image": f"assets/published/{filename}",
        "published_at": now.isoformat(),
    })
    commit_and_push([ROOT / "content" / "published.json"], "Record published Mahabharata post")
    print(f"Published Mahabharata Instagram media {media_id} for {date_key}")


if __name__ == "__main__":
    main()
