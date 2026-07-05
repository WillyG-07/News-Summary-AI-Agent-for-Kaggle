# -*- coding: utf-8 -*-
"""Command‑line interface for the News‑Summary agent.

Usage example:
    python news_cli.py --region Malaysia \
        --interests "League of Legends,Football"

The script runs the three curators, feeds the raw JSON into the
SynthesizerAgent (LLM summarizer) and prints a pretty‑printed JSON list of
cards to stdout.
"""

import argparse
import json
import sys
from pathlib import Path

# Adjust the import path so the script can locate the package when copied.
# When the user copies this file into the project root `backend/`, they can
# simply run `python backend/news_cli.py`.
BASE_DIR = (
    Path(__file__).resolve().parent.parent
)  # points to project root when placed in backend/
sys.path.append(str(BASE_DIR))

# Import curators and synthesizer from the project package
from backend.agents.curators import (
    fetch_global_news,
    fetch_local_malaysia_news,
    fetch_niche_news,
)
from backend.agents.synthesizer import make_synthesizer


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Generate a news‑digest JSON using the multi‑agent pipeline",
    )
    parser.add_argument(
        "--region",
        default="Malaysia",
        help="Region for local news (currently only Malaysia is supported)",
    )
    parser.add_argument(
        "--interests",
        default="League of Legends,Football",
        help="Comma‑separated list of personal‑interest topics",
    )
    return parser


def main(argv=None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    args = build_parser().parse_args(argv)

    # 1️⃣ Fetch raw news
    global_raw = fetch_global_news()
    local_raw = fetch_local_malaysia_news()
    interests = [i.strip() for i in args.interests.split(",") if i.strip()]
    niche_raw = fetch_niche_news(interests)

    # 2️⃣ Summarize via the LLM synthesizer
    synthesizer = make_synthesizer()
    cards_json_str = synthesizer.run_sync(
        {"global": global_raw, "local": local_raw, "niche": niche_raw}
    )
    cards = json.loads(cards_json_str)

    # 3️⃣ Pretty‑print the result
    print(json.dumps({"cards": cards}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
