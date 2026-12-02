"""Find Meta-authorized trending audio and publish a Reel with that audio."""
import json
import os
import random
import time

import requests


def _base():
    version = os.getenv("INSTAGRAM_API_VERSION", "v27.0")
    return f"https://graph.facebook.com/{version}"


def find_trending_music(session=None):
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    session = session or requests.Session()
    response = session.get(
        f"{_base()}/ig_audio",
        params={"audio_type": "music", "user_id": user_id, "access_token": token},
        timeout=45,
    )
    response.raise_for_status()
    tracks = response.json().get("audio", [])
    if not tracks:
        raise RuntimeError("Meta returned no eligible trending music for this account.")
    # Prefer tracks with an ID and duration; the API catalogue is the licensed set
    # Meta permits third-party publishing to use.
    eligible = [
        track for track in tracks
        if track.get("audio_id") and int(track.get("duration_in_ms") or 0) >= 8000
    ]
    if not eligible:
        raise RuntimeError("Meta returned trending tracks, but none had a usable audio ID and duration.")
    return random.choice(eligible), tracks


def publish_reel(video_url, caption):
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    session = requests.Session()
    track, tracks = find_trending_music(session)
    audio_config = {
        "audio_id": track["audio_id"],
        "audio_volume": 100,
        "video_volume": 0,
    }
    created = session.post(
        f"{_base()}/{user_id}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "audio_configuration": json.dumps(audio_config),
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=60,
    )
    created.raise_for_status()
    creation_id = created.json().get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram Reel container response lacked id: {created.text}")

    status_url = f"{_base()}/{creation_id}"
    for _ in range(24):
        status = session.get(
            status_url,
            params={"fields": "status_code", "access_token": token},
            timeout=30,
        )
        status.raise_for_status()
        status_code = status.json().get("status_code")
        if status_code in ("FINISHED", "PUBLISHED"):
            break
        if status_code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram Reel container failed ({status_code}): {status.text}")
        time.sleep(5)
    else:
        raise TimeoutError(f"Instagram Reel container did not finish processing: {creation_id}")

    published = session.post(
        f"{_base()}/{user_id}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=60,
    )
    published.raise_for_status()
    media_id = published.json().get("id")
    if not media_id:
        raise RuntimeError(f"Instagram Reel publish response lacked id: {published.text}")
    return media_id, track, len(tracks)
