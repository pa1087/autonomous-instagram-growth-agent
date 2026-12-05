"""Validate publishing content, workflow YAML, and generated Instagram assets."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from PIL import Image
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONTENT_DIR = ROOT / "content"
WORKFLOWS_DIR = ROOT / ".github" / "workflows"
MEDIA_DIR = ROOT / "assets" / "published"
FEED_SIZE = (1080, 1350)
REEL_SIZE = (1080, 1920)
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_VIDEO_BYTES = 250 * 1024 * 1024


def check_json() -> list[str]:
    errors = []
    for path in sorted(CONTENT_DIR.glob("*.json")):
        try:
            with path.open(encoding="utf-8") as handle:
                data = json.load(handle)
            if path.name == "published.json" and not isinstance(data, list):
                errors.append(f"{path.relative_to(ROOT)} must contain a JSON array")
        except (OSError, json.JSONDecodeError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
    return errors


def check_yaml() -> list[str]:
    errors = []
    for path in sorted(WORKFLOWS_DIR.glob("*.yml")) + sorted(WORKFLOWS_DIR.glob("*.yaml")):
        try:
            with path.open(encoding="utf-8") as handle:
                parsed = yaml.safe_load(handle)
            if not isinstance(parsed, dict):
                errors.append(f"{path.relative_to(ROOT)} must have a YAML mapping at its root")
        except (OSError, yaml.YAMLError) as exc:
            errors.append(f"{path.relative_to(ROOT)}: invalid YAML: {exc}")
    return errors


def _probe_video(path: Path) -> list[str]:
    errors = []
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries",
                "format=duration:stream=codec_type,codec_name,width,height",
                "-of", "json", str(path),
            ],
            check=True, capture_output=True, text=True, timeout=30,
        )
        metadata = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        return [f"{path.relative_to(ROOT)}: ffprobe failed: {exc}"]

    streams = metadata.get("streams", [])
    video = next((item for item in streams if item.get("codec_type") == "video"), None)
    audio = next((item for item in streams if item.get("codec_type") == "audio"), None)
    if not video:
        errors.append(f"{path.relative_to(ROOT)}: no video stream")
        return errors
    if video.get("codec_name") != "h264":
        errors.append(f"{path.relative_to(ROOT)}: expected H.264 video, got {video.get('codec_name')}")
    dimensions = (video.get("width"), video.get("height"))
    if dimensions != REEL_SIZE:
        errors.append(f"{path.relative_to(ROOT)}: expected 1080x1920 Reel, got {dimensions}")
    try:
        duration = float(metadata.get("format", {}).get("duration", 0))
        if not 1 <= duration <= 180:
            errors.append(f"{path.relative_to(ROOT)}: duration must be between 1 and 180 seconds, got {duration}")
    except (TypeError, ValueError):
        errors.append(f"{path.relative_to(ROOT)}: missing/invalid video duration")
    if audio and audio.get("codec_name") != "aac":
        errors.append(f"{path.relative_to(ROOT)}: expected AAC audio when an audio stream is present")
    return errors


def check_media() -> list[str]:
    errors = []
    if not MEDIA_DIR.exists():
        return errors
    for path in sorted(MEDIA_DIR.iterdir()):
        if not path.is_file():
            continue
        size = path.stat().st_size
        suffix = path.suffix.lower()
        if suffix in {".jpg", ".jpeg", ".png"}:
            if size > MAX_IMAGE_BYTES:
                errors.append(f"{path.relative_to(ROOT)}: image exceeds 8 MiB")
                continue
            try:
                with Image.open(path) as image:
                    image.verify()
                with Image.open(path) as image:
                    if image.size not in {FEED_SIZE, REEL_SIZE}:
                        errors.append(
                            f"{path.relative_to(ROOT)}: expected 1080x1350 feed or 1080x1920 Reel, got {image.size}"
                        )
            except Exception as exc:
                errors.append(f"{path.relative_to(ROOT)}: invalid image: {exc}")
        elif suffix == ".mp4":
            if size > MAX_VIDEO_BYTES:
                errors.append(f"{path.relative_to(ROOT)}: video exceeds 250 MiB")
            else:
                errors.extend(_probe_video(path))
    return errors


def main() -> int:
    errors = check_json() + check_yaml() + check_media()
    if errors:
        print("Preflight failed:")
        for error in errors:
            print(f" - {error}")
        return 1
    print("Preflight passed: JSON, workflow YAML, and published media are valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
