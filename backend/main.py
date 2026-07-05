# -*- coding: utf-8 -*-
"""FastAPI entry point that ties the MCP‑exposed tools, curators and the
SynthesizerAgent together.

Endpoint:
    GET /digest?region=Malaysia&interests=League%20of%20Legends,Football

Returns a JSON body with a list of swipe‑card objects ready for the React UI.
"""

import json
from typing import List

from fastapi import FastAPI, Query

# Import the curator functions (they call the MCP tools under the hood)
from .agents.curators import (
    fetch_global_news,
    fetch_local_malaysia_news,
    fetch_niche_news,
)

# Import the SynthesizerAgent factory
from .agents.synthesizer import make_synthesizer

app = FastAPI(title="News Summary Backend")

# Create a single SynthesizerAgent instance – it holds the LLM configuration.
synthesizer = make_synthesizer()


@app.get("/digest")
def get_digest(
    region: str = Query(
        "Malaysia",
        description="Region for local news, currently used only for defaults",
    ),
    interests: str = Query(
        "League of Legends,Football",
        description="Comma‑separated list of user interests",
    ),
):
    """Collect raw news, run the LLM summarizer and return swipe‑card JSON.
    The function is deliberately synchronous – FastAPI will run it in a thread
    pool, which is fine for the prototype.
    """
    # 1️⃣ Global news (always fetched)
    global_raw = fetch_global_news()
    # 2️⃣ Local Malaysian news (region parameter could be used later)
    local_raw = fetch_local_malaysia_news()
    # 3️⃣ Niche interest news – split the comma‑separated string
    interest_list: List[str] = [i.strip() for i in interests.split(",") if i.strip()]
    niche_raw = fetch_niche_news(interest_list)

    # 4️⃣ Run the synthesizer (LLM) to produce cards
    cards_json_str = synthesizer.run(
        {"global": global_raw, "local": local_raw, "niche": niche_raw}
    )
    cards = json.loads(cards_json_str)
    return {"cards": cards}
