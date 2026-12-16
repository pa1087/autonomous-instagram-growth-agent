"""Publish one Telugu quote card as a standalone Instagram feed pipeline."""
import json
import os
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, features

from .instagram_publisher import publish_image

ROOT = Path(__file__).resolve().parents[1]
POST_FILE = ROOT / "content" / "telugu-post.json"
HISTORY_FILE = ROOT / "content" / "published.json"
ASSET_DIR = ROOT / "assets" / "published"
TZ = os.getenv("POSTING_TIMEZONE", "America/New_York")
W, H = 1080, 1350
BG = (245, 239, 226)
INK = (43, 47, 42)
MUTED = (111, 104, 91)
ACCENT = (145, 117, 78)


def load_font(size, bold=False):
    name = "NotoSansTelugu-Bold.ttf" if bold else "NotoSansTelugu-Regular.ttf"
    candidates = [
        f"/usr/share/fonts/truetype/noto/{name}",
        f"/usr/share/fonts/truetype/noto/NotoSerifTelugu-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/noto/NotoSerifTelugu-Regular.ttf",
    ]
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size, layout_engine=ImageFont.Layout.RAQM)
    raise FileNotFoundError(f"Telugu font {name} not installed; install fonts-noto-core.")


def wrap_text(draw, text, font, max_width):
    words = text.split()
    lines, current = [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def render_card(post, output_path):
    if not features.check_feature("raqm"):
        raise RuntimeError("Pillow libraqm is required for correct Telugu shaping.")
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((52, 52, W - 52, H - 52), radius=22,
                           outline=(210, 199, 178), width=3)
    draw.text((100, 112), "మహాభారతం • జీవిత సత్యాలు",
              font=load_font(30, True), fill=ACCENT, direction="ltr")
    draw.line((100, 190, W - 100, 190), fill=(210, 199, 178), width=2)

    text = post["text"]
    font_size = 62
    while font_size >= 42:
        font = load_font(font_size, True)
        lines = wrap_text(draw, text, font, W - 230)
        line_height = int(font_size * 1.75)
        if len(lines) * line_height <= 520:
            break
        font_size -= 2
    else:
        raise ValueError("Telugu quote does not fit the designed card.")

    block_height = len(lines) * line_height
    y = 400 + max(0, (520 - block_height) // 2)
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font, direction="ltr")
        x = (W - (bbox[2] - bbox[0])) // 2
        draw.text((x, y), line, font=font, fill=INK, direction="ltr")
        y += line_height

    draw.line((W // 2 - 58, 1055, W // 2 + 58, 1055), fill=ACCENT, width=3)
    draw.text((100, 1110), "ఒక ఆలోచన • ఒక జీవన సత్యం",
              font=load_font(27), fill=MUTED, direction="ltr")
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    image.save(output_path, "JPEG", quality=94, optimize=True)
    return str(output_path)


def git_commit_and_push(paths, message):
    subprocess.run(["git", "config", "user.name", "instagram-growth-agent"], cwd=ROOT, check=True)
    subprocess.run(["git", "config", "user.email", "actions@users.noreply.github.com"], cwd=ROOT, check=True)
    subprocess.run(["git", "add", *[str(Path(p).relative_to(ROOT)) for p in paths]], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", message], cwd=ROOT, check=True)
    subprocess.run(["git", "push"], cwd=ROOT, check=True)


def main():
    if not os.getenv("GITHUB_REPOSITORY"):
        raise RuntimeError("GITHUB_REPOSITORY is required.")
    if not os.getenv("IG_USER_ID") or not os.getenv("IG_ACCESS_TOKEN"):
        raise RuntimeError("Missing Instagram publishing secrets.")

    post = json.loads(POST_FILE.read_text(encoding="utf-8"))
    history = json.loads(HISTORY_FILE.read_text(encoding="utf-8")) if HISTORY_FILE.exists() else []
    if any(item.get("content_id") == post["id"] for item in history):
        print(f"Already published content_id={post['id']}; skipping.")
        return

    now = datetime.now(ZoneInfo(TZ))
    stamp = now.strftime("%Y%m%d-%H%M%S")
    image_path = ASSET_DIR / f"telugu-quote-{stamp}.jpg"
    render_card(post, image_path)

    # Commit the generated public asset before asking Meta to fetch its URL.
    git_commit_and_push([image_path], "Add Telugu Instagram quote card")
    repo = os.environ["GITHUB_REPOSITORY"]
    branch = os.getenv("GITHUB_REF_NAME", "main")
    image_url = f"https://raw.githubusercontent.com/{repo}/{branch}/assets/published/{image_path.name}"
    caption = f'{post["text"]}\n\n{" ".join(post["hashtags"])}'
    media_id = publish_image(image_url, caption)
    print(f"INSTAGRAM_PUBLISH_CONFIRMED media_id={media_id}", flush=True)

    history.append({
        "date": now.date().isoformat(),
        "slot": "telugu_quote",
        "content_id": post["id"],
        "media_id": media_id,
        "media_type": "IMAGE",
        "image": f"assets/published/{image_path.name}",
        "published_at": now.isoformat(),
    })
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    git_commit_and_push([HISTORY_FILE], "Record published Telugu Instagram post")
    print(json.dumps({"published": True, "media_id": media_id, "content_id": post["id"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
