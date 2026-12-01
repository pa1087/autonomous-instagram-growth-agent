"""Publish a JPEG image through the Instagram Login API (no Facebook Page)."""
import os
import time

import requests


def publish_image(image_url, caption):
    """Create and publish an image using an Instagram User access token."""
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    version = os.getenv("INSTAGRAM_API_VERSION", "v27.0")
    base = f"https://graph.instagram.com/{version}/{user_id}"
    session = requests.Session()

    created = session.post(
        f"{base}/media",
        data={
            "image_url": image_url,
            "caption": caption,
            "alt_text": "An original daily reflection inspired by themes in Ikigai.",
            "access_token": token,
        },
        timeout=60,
    )
    created.raise_for_status()
    creation_id = created.json().get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram media container response lacked id: {created.text}")

    # Instagram may still be fetching/processing the public image URL.
    status_url = f"https://graph.instagram.com/{version}/{creation_id}"
    for _ in range(12):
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
            raise RuntimeError(f"Instagram media container failed ({status_code}): {status.text}")
        time.sleep(5)
    else:
        raise TimeoutError(f"Instagram media container did not finish processing: {creation_id}")

    published = session.post(
        f"{base}/media_publish",
        data={"creation_id": creation_id, "access_token": token},
        timeout=60,
    )
    published.raise_for_status()
    media_id = published.json().get("id")
    if not media_id:
        raise RuntimeError(f"Instagram publish response lacked id: {published.text}")
    return media_id
