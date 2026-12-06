from datetime import datetime
import hashlib
import os
from uuid import UUID

import requests


ASKNEWS_URL = "https://api.asknews.app/v1/news/search"
NEWS_QUERY = "Bitcoin and cryptocurrency markets, gold prices, Federal Reserve rates and US inflation"


class NewsFetchError(RuntimeError):
    pass


def fetch_news(max_age_hours=24):
    token = os.getenv("ASKNEWS_API_KEY", "").strip()
    if not token:
        raise NewsFetchError("ASKNEWS_API_KEY is required")

    try:
        response = requests.get(
            ASKNEWS_URL,
            headers={"Authorization": f"Bearer {token}"},
            params={
                "query": NEWS_QUERY,
                "method": "nl",
                "hours_back": max_age_hours,
                "time_filter": "pub_date",
                "n_articles": 20,
                "return_type": "dicts",
                "podcasts": "none",
            },
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
    except requests.HTTPError as error:
        status = error.response.status_code
        if status in (401, 403):
            raise NewsFetchError(f"AskNews HTTP {status}: verify the API key and its news scope") from None
        raise NewsFetchError(f"AskNews HTTP {status}") from None
    except requests.RequestException:
        raise NewsFetchError("AskNews request failed or returned invalid JSON") from None

    articles = payload.get("as_dicts") if isinstance(payload, dict) else None
    if not isinstance(articles, list):
        raise NewsFetchError("AskNews did not return a list of articles in as_dicts")

    normalized = []
    for article in articles:
        if not isinstance(article, dict):
            continue
        headline = article.get("eng_title") or article.get("title")
        if not isinstance(headline, str) or not headline.strip():
            continue
        try:
            article_id = UUID(article["article_id"])
            published = datetime.fromisoformat(article["pub_date"].replace("Z", "+00:00"))
        except (KeyError, AttributeError, TypeError, ValueError):
            continue
        if published.tzinfo is None:
            continue

        # Use negative SQLite IDs for AskNews so they cannot collide with Finnhub IDs.
        digest = hashlib.sha256(article_id.bytes).digest()
        sqlite_id = int.from_bytes(digest[:8], "big") >> 1
        normalized.append({
            "id": -1 - sqlite_id,
            "headline": headline.strip(),
            "summary": article.get("summary"),
            "source": article.get("domain_url") or article.get("source_id"),
            "url": article.get("article_url"),
            "datetime": int(published.timestamp()),
        })

    if articles and not normalized:
        raise NewsFetchError("AskNews returned articles without usable IDs, titles or publication dates")
    return normalized
