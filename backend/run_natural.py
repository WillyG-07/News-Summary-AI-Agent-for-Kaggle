# -*- coding: utf-8 -*-
"""Natural‑language entry point for the News‑Summary agent.

Example usage:
    python run_natural.py "malaysia news recently"
    python run_natural.py "technology and health news"

The script parses a plain‑English query, determines region and interest keywords,
fetches news via the existing curators, summarises with the LLM synthesiser,
and prints up to 5 cards (or fewer if less data is returned).
"""

import argparse
import json
import sys
from pathlib import Path

# Ensure the project root is on PYTHONPATH
BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(BASE_DIR))

from backend.agents.curators import (
    fetch_global_news,
    fetch_local_malaysia_news,
    fetch_niche_news,
)
from backend.agents.synthesizer import make_synthesizer


def parse_query(query: str):
    """Very lightweight parser.
    Returns (region, interests_list).
    - If the word "malaysia" appears, use Malaysia as region; otherwise default to Malaysia.
    - All other non‑stop‑words become interest keywords (max 3).
    """
    lower = query.lower()
    stop = {"news", "recently", "today", "now", "global", "malaysia"}
    # Replace common separators with commas, split into tokens
    tokens = []
    for part in lower.replace(" and ", ",").replace(" & ", ",").split(","):
        for word in part.split():
            if word and word not in stop:
                tokens.append(word)
    region = "Malaysia" if "malaysia" in lower else "Global"
    interests = tokens[:3]
    return region, interests


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the news‑summary agent with a natural‑language query")
    parser.add_argument("query", nargs="+", help="Plain‑English description, e.g. 'malaysia news recently'")
    parser.add_argument("--max", type=int, default=5, help="Maximum number of cards to display (default 5)")
    return parser


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    args = build_parser().parse_args(argv)

    query_str = " ".join(args.query)
    region, interests = parse_query(query_str)

    # Fetch news (region currently only affects the local Malaysia source)
    is_malaysia = region.lower() == "malaysia"
    global_raw = fetch_global_news()
    local_raw = fetch_local_malaysia_news() if is_malaysia else None
    niche_raw = fetch_niche_news(interests) if interests else None

    # IMPORTANT: niche (interest-specific) results are added FIRST when
    # present, then local, then global. The synthesizer processes dict keys
    # in insertion order, and results get truncated to `--max` cards — if
    # generic global/local news went first, it would fill the whole quota
    # before the user's actual requested interest ever got a chance to show.
    inputs = {}
    if niche_raw:
        inputs["niche"] = niche_raw
    if local_raw:
        inputs["local"] = local_raw
    # Only fall back to global news if there's nothing more specific to show,
    # or if the user didn't specify a region/interest at all.
    if not niche_raw and not local_raw:
        inputs["global"] = global_raw
    elif not is_malaysia:
        # Still include some global context, but after the specific results.
        inputs["global"] = global_raw

    synthesizer = make_synthesizer()
    cards_json_str = synthesizer.run_sync(inputs)
    cards = json.loads(cards_json_str)

    limited = cards[: args.max]
    print(json.dumps({"cards": limited}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
