import os
import sys
import json
import feedparser
import requests
from googlesearch import search

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

PREFS_FILE = os.path.join(DATA_DIR, "user_prefs.json")
BOOKMARKS_FILE = os.path.join(DATA_DIR, "bookmarks.json")

# Get a free key at https://newsapi.org/register (100 requests/day on free tier).
# Set it as an environment variable, e.g. in your .env file:
#   NEWS_API_KEY=your_key_here
NEWS_API_KEY = os.getenv("NEWS_API_KEY")


def fetch_rss(url: str) -> str:
    """
    Fetches news items from a given RSS feed URL.
    Returns a JSON string containing a list of dictionaries with 'title', 'summary', 'link', and 'published' keys.
    """
    try:
        # Use requests with a realistic User-Agent to avoid being blocked
        import requests
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=10)
        response.raise_for_status()
        # Parse the retrieved content with feedparser
        feed = feedparser.parse(response.content)
        results = []
        # Limit to 10 latest stories to save context length
        for entry in feed.entries[:10]:
            # Some RSS feeds store the content/summary under 'description' or 'summary'
            desc = entry.get("summary", entry.get("description", ""))
            if isinstance(desc, dict):
                desc = desc.get("value", "")

            results.append(
                {
                    "title": entry.get("title", ""),
                    "summary": desc,
                    "link": entry.get("link", ""),
                    "published": entry.get("published", entry.get("updated", "")),
                }
            )
        if not results:
            print(f"[fetch_rss] WARNING: '{url}' returned 0 entries (feed empty or unrecognized format).", file=sys.stderr)
        return json.dumps(results, ensure_ascii=False)
    except Exception as e:
        print(f"[fetch_rss] ERROR: Failed to fetch '{url}': {e}", file=sys.stderr)
        # Always return a list (never a dict) so callers that do
        # `isinstance(items, list)` can distinguish "empty" from "malformed".
        return json.dumps([])


# NewsAPI's top-headlines endpoint only accepts these fixed categories.
# When an interest tag matches one of these, top-headlines gives far more
# topically relevant results than a raw keyword search over /everything.
_NEWSAPI_CATEGORIES = {"business", "entertainment", "general", "health", "science", "sports", "technology"}

# A few common synonyms that map onto NewsAPI's fixed category names.
_CATEGORY_SYNONYMS = {
    "tech": "technology",
    "football": "sports",
    "basketball": "sports",
    "soccer": "sports",
    "movies": "entertainment",
    "film": "entertainment",
    "celebrity": "entertainment",
    "finance": "business",
    "economy": "business",
    "wellness": "health",
    "medicine": "health",
}


def _search_news_via_newsapi(query: str) -> list:
    """
    Query NewsAPI.org. If the query maps to one of NewsAPI's fixed categories
    (sports, technology, health, etc.) use the curated /top-headlines endpoint,
    which is far more topically relevant than a raw keyword search. Otherwise
    fall back to /everything, sorted by relevancy (not just recency) and with
    multi-word queries quoted as an exact phrase to reduce noise.
    Raises on failure.
    """
    tag = query.strip().lower()
    category = tag if tag in _NEWSAPI_CATEGORIES else _CATEGORY_SYNONYMS.get(tag)

    if category:
        resp = requests.get(
            "https://newsapi.org/v2/top-headlines",
            params={
                "category": category,
                "language": "en",
                "pageSize": 5,
                "apiKey": NEWS_API_KEY,
            },
            timeout=10,
        )
    else:
        # Multi-word queries as an exact phrase cut down on loose keyword matches
        # (e.g. "sports" matching any article that merely mentions the word).
        q = f'"{query.strip()}"' if " " in query.strip() else query.strip()
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": q,
                "language": "en",
                "sortBy": "relevancy",
                "pageSize": 5,
                "apiKey": NEWS_API_KEY,
            },
            timeout=10,
        )

    resp.raise_for_status()
    data = resp.json()
    if data.get("status") != "ok":
        raise ValueError(f"NewsAPI returned status={data.get('status')}: {data.get('message')}")
    articles = data.get("articles", [])
    results = []
    for a in articles:
        results.append(
            {
                "title": a.get("title", ""),
                "summary": a.get("description") or a.get("content") or "",
                "link": a.get("url", ""),
                "published": a.get("publishedAt", ""),
            }
        )
    return results


def search_news(query: str) -> str:
    """
    Searches for news related to the query.
    Tries NewsAPI.org first (if NEWS_API_KEY is set), falls back to keyless
    Google Search scraping, and only falls back to mock data as a last resort.
    Returns a JSON string containing titles and snippets.
    """
    # 1) Preferred: real News API (requires a free key from newsapi.org)
    if NEWS_API_KEY:
        try:
            results = _search_news_via_newsapi(query)
            if results:
                return json.dumps(results, ensure_ascii=False)
            print(f"[search_news] WARNING: NewsAPI returned 0 articles for '{query}'; trying fallback.", file=sys.stderr)
        except Exception as e:
            print(f"[search_news] WARNING: NewsAPI request failed for '{query}' ({e}); trying fallback.", file=sys.stderr)
    else:
        print("[search_news] NOTE: NEWS_API_KEY not set — skipping NewsAPI, using keyless scraping instead. "
              "Get a free key at https://newsapi.org/register for more reliable results.", file=sys.stderr)

    # 2) Fallback: keyless Google Search scraping (unreliable, frequently blocked)
    try:
        results = []
        search_results = search(
            query, num_results=5, advanced=True, sleep_interval=1, lang="en"
        )
        for res in search_results:
            if not res.title and not res.description:
                continue
            results.append(
                {
                    "title": res.title,
                    "summary": res.description,
                    "link": res.url,
                    "published": "Recent",
                }
            )
        if not results:
            raise ValueError("search returned no usable results")
        return json.dumps(results, ensure_ascii=False)
    except Exception as e:
        # 3) Last resort: mock data, clearly labeled so it's never mistaken for real news.
        print(f"[search_news] WARNING: keyless search for '{query}' failed ({e}); "
              f"returning simulated mock result instead of real news.", file=sys.stderr)
        mock_news = [
            {
                "title": f"[SIMULATED] Latest update on {query}",
                "summary": f"This is a simulated placeholder — the live search for '{query}' failed or was rate-limited. This is NOT real news.",
                "link": "https://example.com/news",
                "published": "Today",
            }
        ]
        return json.dumps(mock_news, ensure_ascii=False)


def get_user_preferences() -> str:
    """
    Retrieves the user's news preferences (e.g., country, local outlets, personal interest tags).
    Returns a JSON string.
    """
    if not os.path.exists(PREFS_FILE):
        default_prefs = {
            "region": "Malaysia",
            "interests": ["League of Legends", "Football"],
        }
        with open(PREFS_FILE, "w", encoding="utf-8") as f:
            json.dump(default_prefs, f, indent=2)
        return json.dumps(default_prefs)

    with open(PREFS_FILE, "r", encoding="utf-8") as f:
        return f.read()


def save_user_preferences(region: str, interests: list[str]) -> str:
    """
    Saves the user's news preferences (region and interest tags).
    Returns a JSON status string.
    """
    sanitized_interests = [str(x).strip()[:50] for x in interests[:2]]
    prefs = {"region": region.strip()[:30], "interests": sanitized_interests}
    with open(PREFS_FILE, "w", encoding="utf-8") as f:
        json.dump(prefs, f, indent=2)
    return json.dumps({"status": "success", "preferences": prefs})


def get_bookmarks() -> str:
    """
    Retrieves all news cards bookmarked by the user.
    Returns a JSON string.
    """
    if not os.path.exists(BOOKMARKS_FILE):
        return json.dumps([])
    with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
        return f.read()


def save_bookmark(
    card_id: str, title: str, summary: str, url: str, category: str
) -> str:
    """
    Bookmarks a news card for reading later.
    Returns a JSON status string.
    """
    bookmarks = []
    if os.path.exists(BOOKMARKS_FILE):
        try:
            with open(BOOKMARKS_FILE, "r", encoding="utf-8") as f:
                bookmarks = json.load(f)
        except Exception:
            bookmarks = []

    if any(b.get("card_id") == card_id for b in bookmarks):
        return json.dumps({"status": "already_exists"})

    bookmarks.append(
        {
            "card_id": card_id,
            "title": title,
            "summary": summary,
            "url": url,
            "category": category,
        }
    )

    with open(BOOKMARKS_FILE, "w", encoding="utf-8") as f:
        json.dump(bookmarks, f, indent=2)
    return json.dumps({"status": "success"})
