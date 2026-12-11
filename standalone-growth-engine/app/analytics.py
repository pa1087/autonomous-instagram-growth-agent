"""Read-only Instagram account insights. Requires Meta-approved insights access."""
import os
import requests

def account_insights():
    uid=os.getenv("IG_USER_ID"); token=os.getenv("IG_ACCESS_TOKEN")
    if not uid or not token:
        raise RuntimeError("IG_USER_ID and IG_ACCESS_TOKEN are required for analytics.")
    version=os.getenv("INSTAGRAM_API_VERSION","v27.0")
    url=f"https://graph.facebook.com/{version}/{uid}/insights"
    params={"metric":"reach,views,total_interactions,profile_views","period":"day",
            "access_token":token}
    response=requests.get(url,params=params,timeout=30)
    response.raise_for_status()
    return response.json()
