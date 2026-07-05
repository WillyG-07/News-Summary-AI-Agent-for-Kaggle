# -*- coding: utf-8 -*-
"""Interactive demo for the News‑Summary agent.

Run this script and type plain‑English queries such as:
    malaysia news recently
    technology and health news
The agent will fetch, summarise and display up to 5 readable news items.
"""

import sys
from pathlib import Path
import json
import os
from dotenv import load_dotenv

# Ensure project root is on PYTHONPATH
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

# Load environment variables from .env (explicit path — don't rely on
# load_dotenv()'s auto-discovery, which depends on the current working
# directory you launched the script from).
env_path = BASE_DIR / ".env"
load_dotenv(dotenv_path=env_path)
if not os.getenv("NEWS_API_KEY"):
    print(f"[interactive_demo] WARNING: NEWS_API_KEY not found after loading {env_path} "
          f"(exists={env_path.exists()}). search_news() will fall back to less reliable methods.")


from backend.agents.curators import (
    fetch_global_news,
    fetch_local_malaysia_news,
    fetch_niche_news,
)
from backend.agents.synthesizer import make_synthesizer


def parse_query(query: str):
    """Lightweight parser used by the CLI.
    Returns (region, interests list)."""
    lower = query.lower()
    stop = {"news", "recently", "today", "now", "global", "malaysia"}
    tokens = []
    for part in lower.replace(" and ", ",").replace(" & ", ",").split(","):
        for word in part.split():
            if word and word not in stop:
                tokens.append(word)
    region = "Malaysia" if "malaysia" in lower else "Global"
    interests = tokens[:3]
    return region, interests


def display_cards(cards, max_items=5):
    """Print cards in a human‑readable format."""
    for i, card in enumerate(cards[:max_items], start=1):
        print(f"\n--- News {i} ---")
        print(f"Title    : {card.get('title')}")
        print(f"Summary  : {card.get('summary')}")
        print(f"Source   : {card.get('url')}")
        print(f"Published: {card.get('published')}")


def main():
    synthesizer = make_synthesizer()
    print("Welcome to the News-Summary interactive demo. Type 'exit' or 'quit' to leave.")
    while True:
        try:
            query = input("\nEnter your news request: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not query:
            continue
        if query.lower() in {"exit", "quit"}:
            print("Goodbye!")
            break
        # Parse the query into region and interest keywords
        region, interests = parse_query(query)
        print(f"DEBUG: region={region}, interests={interests}")
        # Fetch data
        global_raw = fetch_global_news()
        local_raw = fetch_local_malaysia_news() if region.lower() == "malaysia" else fetch_global_news()
        niche_raw = fetch_niche_news(interests)
        # Choose appropriate sources based on region and interests.
        # IMPORTANT: niche (interest-specific) results are added FIRST when
        # present. display_cards only shows the first `max_items` cards, and
        # global/local feeds can return up to 10 items — if global went first,
        # it would completely fill the display quota before the user's actual
        # requested interest ever got a chance to show up.
        inputs = {}
        if interests:
            inputs["niche"] = niche_raw
        if region.lower() == "malaysia":
            inputs["local"] = local_raw
        else:
            inputs["global"] = global_raw
        # Synthesize cards
        cards_json = synthesizer.run_sync(inputs)
        cards = json.loads(cards_json)
        display_cards(cards)

if __name__ == "__main__":
    main()
