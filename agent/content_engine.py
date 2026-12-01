"""Select original, unused reflections; never scrape or reproduce copyrighted text."""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load_content(path=ROOT / "content" / "ikigai.json"):
    return json.loads(Path(path).read_text(encoding="utf-8"))

def load_history(path=ROOT / "content" / "published.json"):
    p = Path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []

def choose_post(items=None, history=None, rng=None):
    items = items if items is not None else load_content()
    history = history if history is not None else load_history()
    used = {entry.get("content_id") for entry in history}
    available = [item for item in items if item["id"] not in used]
    if not available:
        raise RuntimeError("Content library exhausted; add more original reflections.")
    return (rng or random.SystemRandom()).choice(available)

def save_history(entry, path=ROOT / "content" / "published.json"):
    p = Path(path)
    history = load_history(p)
    history.append(entry)
    p.write_text(json.dumps(history, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
