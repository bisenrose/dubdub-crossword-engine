"""One day's news from the Guardian Open Platform: headline, standfirst and full text."""
import json
import os
import time
import urllib.parse
import urllib.request

from .config import DATA, SECTIONS

API = "https://content.guardianapis.com/search"
BODY_CHARS = 4000


def _get(params: dict) -> dict:
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))
    return {}


def fetch_day(date: str, per_topic: int = 14) -> list[dict]:
    """Articles published on `date` (YYYY-MM-DD, UTC), grouped by topic. Cached on disk."""
    cache = DATA / f"news_{date}.json"
    if cache.exists():
        return json.loads(cache.read_text())
    key = os.getenv("GUARDIAN_API_KEY", "test")   # "test" works for light use
    articles = []
    for topic, sections in SECTIONS.items():
        res = _get({"section": "|".join(sections), "from-date": date, "to-date": date,
                    "use-date": "published", "order-by": "newest",
                    "show-fields": "headline,trailText,bodyText", "page-size": 40,
                    "api-key": key}).get("response", {}).get("results", [])
        kept = 0
        for item in res:
            f = item.get("fields", {})
            body = (f.get("bodyText") or "").strip()
            pub = item.get("webPublicationDate", "")[:10]
            if pub != date or len(body) < 600:
                continue
            articles.append({
                "id": f"{topic[:2]}{kept + 1}",
                "topic": topic,
                "title": (f.get("headline") or item.get("webTitle", "")).strip(),
                "standfirst": (f.get("trailText") or "").strip(),
                "url": item.get("webUrl", ""),
                "published_date": pub,
                "body": body[:BODY_CHARS],
            })
            kept += 1
            if kept >= per_topic:
                break
        time.sleep(1)
    if not articles:
        raise RuntimeError(f"No Guardian articles found for {date}")
    DATA.mkdir(exist_ok=True)
    cache.write_text(json.dumps(articles, indent=1))
    return articles
