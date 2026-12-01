"""Publish an image to an authorized Instagram Professional account."""
import os
import requests

def publish_image(image_url, caption):
    user_id = os.environ["IG_USER_ID"]
    token = os.environ["IG_ACCESS_TOKEN"]
    version = os.getenv("META_GRAPH_API_VERSION", "v22.0")
    base = f"https://graph.facebook.com/{version}/{user_id}"
    session = requests.Session()
    created = session.post(
        f"{base}/media",
        data={"image_url": image_url, "caption": caption, "access_token": token},
        timeout=60,
    )
    created.raise_for_status()
    creation_id = created.json().get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram media container response lacked id: {created.text}")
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
