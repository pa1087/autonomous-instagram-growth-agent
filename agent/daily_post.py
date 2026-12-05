"""Daily, idempotent Instagram post runner."""
import argparse
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from .content_engine import choose_post, load_history, save_history
from .image_generator import render
from .instagram_publisher import publish_image

ROOT = Path(__file__).resolve().parents[1]
TZ = os.getenv("POSTING_TIMEZONE", "America/New_York")
HOUR = int(os.getenv("POSTING_HOUR", "9"))
ASSET_DIR = ROOT / "assets" / "published"

def caption_for(post):
    tags = "#Ikigai #DailyReflection #PurposefulLiving #Mindset #PersonalGrowth"
    return f'{post["text"]}\n\n{post["attribution"]}.\n\n{tags}'

def commit_and_push(paths, message):
    """Commit selected generated files and push with the workflow token."""
    subprocess.run(["git", "config", "user.name", "instagram-growth-agent"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", *[str(Path(p).relative_to(ROOT)) for p in paths]], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    # Rebase if another workflow or maintainer updates main before this push.
    for attempt in range(3):
        push = subprocess.run(["git", "push"], cwd=ROOT, capture_output=True, text=True)
        if push.returncode == 0:
            return
        subprocess.run(["git", "fetch", "origin", "main"], cwd=ROOT, check=True)
        rebase = subprocess.run(["git", "rebase", "origin/main"], cwd=ROOT, capture_output=True, text=True)
        if rebase.returncode != 0:
            subprocess.run(["git", "rebase", "--abort"], cwd=ROOT, check=False)
            raise RuntimeError("Could not rebase " + message + ": " + rebase.stderr)
    raise RuntimeError("Could not push " + message + " after 3 attempts: " + push.stderr)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    now = datetime.now(ZoneInfo(TZ))
    date_key = now.date().isoformat()
    slot = os.getenv("POSTING_SLOT", "ikigai")
    history = load_history()
    if not args.force and any(item.get("date") == date_key and item.get("slot", "ikigai") == slot for item in history):
        print(f"Already published {slot} slot for {date_key}; skipping.")
        return
    post = choose_post(history=history)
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
    # Publish the JPEG to the public repository BEFORE Meta fetches its URL.
    commit_and_push([image_path], "Add daily Instagram image asset")
    image_url = f"https://raw.githubusercontent.com/{repo}/{branch}/assets/published/{filename}"
    media_id = publish_image(image_url, caption_for(post))
    print(f"INSTAGRAM_PUBLISH_CONFIRMED media_id={media_id}", flush=True)
    save_history({
        "date": date_key,
        "slot": slot,
        "content_id": post["id"],
        "media_id": media_id,
        "image": f"assets/published/{filename}",
        "published_at": now.isoformat(),
    })
    commit_and_push([ROOT / "content" / "published.json"], "Record published Instagram post")
    print(f"Published Instagram media {media_id} for {date_key}")

if __name__ == "__main__":
    main()
