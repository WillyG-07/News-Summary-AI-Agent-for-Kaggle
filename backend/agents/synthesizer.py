# -*- coding: utf-8 -*-
"""SynthesizerAgent: LLM‑driven summarizer for news cards.

It receives a dict with three keys:
    "global" → JSON string of global news items
    "local"  → JSON string of local (Malaysia) news items
    "niche"  → JSON string of interest‑based news items

The agent parses each list, calls the LLM (via ADK `LlmAgent`) to produce a short
card for every article, and returns a JSON list of card objects:
{
    "id": "<uuid>",
    "title": "<concise title>",
    "summary": "<2‑sentence summary>",
    "details": "<optional 3‑bullet details>",
    "url": "<source link>",
    "category": "global|local|niche"
}
"""

import json
import uuid
from typing import List, Dict, Any

from google.adk.agents import LlmAgent
from google.adk.workflow import Node
from backend.llm.gemini_summarizer import summarize
# Prompt template for the LLM
_SUMMARY_PROMPT = """
You are a concise news summarizer. Given the following article metadata:
Title: {title}\nSummary: {summary}\nLink: {link}\nPublished: {published}\n
Generate a short card (max 2 sentences) that a user can read in a swipeable UI. Also provide three bullet‑point key details if possible.
Return a JSON object with keys: title, summary, details (list of three strings), url, published.
"""


class SynthesizerAgent(Node):
    """ADK node that converts raw news items into swipe‑card JSON.
    The `run` method expects a dict where each value is a JSON‑encoded list of
    raw news dictionaries and returns a JSON string of card objects.
    """

    llm: LlmAgent | None = None  # optional field for pydantic validation

    def __init__(self, llm_agent: LlmAgent):
        super().__init__(name="SynthesizerAgent")
        self.llm = llm_agent


    def _summarize_item(self, item: Dict[str, Any], category: str) -> Dict[str, Any]:
        # Use Gemini helper to get a concise card.
        try:
            card = summarize(item)
        except Exception:
            # Fallback to simple extraction if Gemini fails.
            card = {
                "title": item.get("title", "")[:120],
                "summary": item.get("summary", "")[:200],
                "details": [],
                "url": item.get("link", ""),
                "published": item.get("published", ""),
            }
        # Enrich with id and category
        card["id"] = str(uuid.uuid4())
        card["category"] = category
        return card

    def run(self, inputs: Dict[str, str]) -> str:
        aggregated: List[Dict[str, Any]] = []
        for category, raw_json in inputs.items():
            try:
                items = json.loads(raw_json)
            except Exception:
                items = []
            if not isinstance(items, list):
                continue
            for itm in items:
                aggregated.append(self._summarize_item(itm, category))
        return json.dumps(aggregated, ensure_ascii=False)

    def run_sync(self, inputs: Dict[str, str]) -> str:
        """Synchronous wrapper that calls the node's run implementation.
        This avoids the BaseNode.run signature mismatch when the CLI invokes the agent.
        """
        return self.run(inputs)
def make_synthesizer() -> SynthesizerAgent:
    """Factory that creates a SynthesizerAgent with a default LLM configuration.
    Adjust the model name or temperature here if you want a different behaviour.
    """
    llm = LlmAgent(
        name="gemini",
        model="gemini-1.5-pro",
    )
    return SynthesizerAgent(llm)
