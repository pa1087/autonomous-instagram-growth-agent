"""Publish Instagram Reels with an explicitly selected Meta-authorized audio track."""
import json
import os
import time

import requests


def _base():
    # GitHub Actions may pass an empty repository variable when it is unset.
    # Treat an empty value the same as a missing value so URLs never become
    # https://graph.facebook.com//...
    version = (os.getenv("INSTAGRAM_API_VERSION") or "v27.0").strip()
    if not version:
        version = "v27.0"
    if not version.startswith("v"):
        version = f"v{version}"
    return f"https://graph.facebook.com/{version}"


def find_trending_music(session=None, search_query=None, audio_id=None):
    """Select a usable track by exact configured ID, or by catalogue search.

    An explicit audio ID avoids relying on undocumented/free-text catalogue search.
    The ID must be available to this Instagram professional account.
    """
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    session = session or requests.Session()
    params = {"audio_type": "music", "user_id": user_id, "access_token": token}
    if search_query:
        params["search_query"] = search_query
    response = session.get(f"{_base()}/ig_audio", params=params, timeout=45)
    response.raise_for_status()
    tracks = response.json().get("audio", [])

    eligible = [
        track for track in tracks
        if track.get("audio_id") and int(track.get("duration_in_ms") or 0) >= 8000
    ]
    if audio_id:
        selected = next((t for t in eligible if str(t.get("audio_id")) == str(audio_id)), None)
        if selected:
            return selected, tracks
        raise RuntimeError(
            f"Configured Instagram audio ID {audio_id!r} was not returned as eligible "
            "for this account. Confirm the ID is available to this professional account."
        )

    if search_query:
        needle = search_query.casefold().replace(" ", "")
        eligible = [
            track for track in eligible
            if needle in str(track.get("title", "")).casefold().replace(" ", "")
            or needle in str(track.get("display_artist", "")).casefold().replace(" ", "")
        ]
    if not eligible:
        raise RuntimeError(
            f'No eligible audio track matched "{search_query or "trending"}". '
            "Set an explicit eligible audio ID or choose a different catalogue search."
        )
    return eligible[0], tracks


def publish_reel(video_url, caption, search_query=None, audio_id=None, embedded_audio=False):
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    session = requests.Session()
    track, tracks = (None, []) if embedded_audio else find_trending_music(
        session, search_query=search_query, audio_id=audio_id
    )
    audio_config = None if embedded_audio else {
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
            **({"audio_configuration": json.dumps(audio_config)} if audio_config else {}),
            "share_to_feed": "true",
            "access_token": token,
        },
        timeout=60,
    )
    if not created.ok:
        try:
            error_payload = created.json()
        except ValueError:
            error_payload = {"raw_response": created.text[:4000]}
        raise RuntimeError(
            "Instagram Reel container creation failed "
            f"(HTTP {created.status_code}): {json.dumps(error_payload, ensure_ascii=False)}"
        )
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
