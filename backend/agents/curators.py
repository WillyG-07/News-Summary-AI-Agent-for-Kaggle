# -*- coding: utf-8 -*-
"""Curator agents for different news scopes.
These agents use the MCP-exposed tools (fetch_rss, search_news) to gather
raw news items. They do *no* LLM processing – they simply return the raw
JSON strings which will be consumed by the Synthesizer agent.
"""

from typing import List
import json
import sys

# The MCP server registers its tools globally; when this module runs within
# the same process they are available as plain Python callables.
# We import them from the local `tools` module for simplicity.
from .. import tools


def fetch_global_news() -> str:
    """Fetch a handful of global news items.

    Returns:
        A JSON string list of news dictionaries.
    """
    # Example public RSS feed for world news (BBC World)
    rss_url = "http://feeds.bbci.co.uk/news/world/rss.xml"
    return tools.fetch_rss(rss_url)


def fetch_local_malaysia_news() -> str:
    """Fetch English, Malay, and Chinese Malaysian news.

    Returns:
        A JSON string list merging the three language feeds.
    """
    # NOTE: the previous URLs here (bernama.com/rss/bernama_home.xml,
    # malaysiakini.com/rss, sinchew.com.my/feed) were all dead/incorrect paths,
    # which is the main reason this function was silently falling through to
    # sample data every time. These are verified working feeds instead.
    feeds = [
        "https://bernama.com/en/rssfeed.php",           # Bernama (EN, official)
        "https://www.freemalaysiatoday.com/feed/",      # Free Malaysia Today (EN)
        "https://www.malaymail.com/feed/rss/malaysia",  # Malay Mail (EN)
    ]
    all_items: List[dict] = []
    for url in feeds:
        raw = tools.fetch_rss(url)
        try:
            items = json.loads(raw)
            if isinstance(items, list):
                all_items.extend(items)
            else:
                print(f"[fetch_local_malaysia_news] WARNING: '{url}' returned non-list JSON, skipping.", file=sys.stderr)
        except json.JSONDecodeError:
            print(f"[fetch_local_malaysia_news] WARNING: '{url}' returned invalid JSON, skipping.", file=sys.stderr)
            continue
    # If no items were fetched (e.g., network issues), fall back to a web search for Malaysia news
    if not all_items:
        print("[fetch_local_malaysia_news] All RSS feeds returned 0 items — falling back to search_news().", file=sys.stderr)
        # Try a keyword search via the built‑in search_news tool
        raw_search = tools.search_news('Malaysia news')
        try:
            search_items = json.loads(raw_search)
            if isinstance(search_items, list):
                all_items.extend(search_items)
        except json.JSONDecodeError:
            pass
        # If the search still returned nothing, use the sample data as a final fallback
        if not all_items:
            print("[fetch_local_malaysia_news] search_news() also failed — using hardcoded sample data as last resort.", file=sys.stderr)
            all_items = [
                {
                    "title": "[SAMPLE] Sample Malaysia News 1",
                    "summary": "This is a demo summary for a Malaysian news article — all live sources failed.",
                    "link": "https://example.com/malaysia1",
                    "published": "2026-07-03"
                },
                {
                    "title": "[SAMPLE] Sample Malaysia News 2",
                    "summary": "Another demo summary for a Malaysian news article — all live sources failed.",
                    "link": "https://example.com/malaysia2",
                    "published": "2026-07-03"
                }
            ]
    return json.dumps(all_items, ensure_ascii=False)


def fetch_niche_news(interests: List[str]) -> str:
    """Fetch news for user‑selected interest tags.

    Args:
        interests: List of interest strings, e.g. ["League of Legends", "Football"].

    Returns:
        A JSON string list of news items.
    """
    combined: List[dict] = []
    for tag in interests:
        # Use key‑less search as a fallback when no dedicated RSS exists.
        raw = tools.search_news(tag)
        try:
            items = json.loads(raw)
            if isinstance(items, list):
                combined.extend(items)
            else:
                print(f"[fetch_niche_news] WARNING: search for '{tag}' returned non-list JSON, skipping.", file=sys.stderr)
        except json.JSONDecodeError:
            print(f"[fetch_niche_news] WARNING: search for '{tag}' returned invalid JSON, skipping.", file=sys.stderr)
            continue
    return json.dumps(combined, ensure_ascii=False)
