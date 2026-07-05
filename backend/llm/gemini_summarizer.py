import os
import json
import google.generativeai as genai
from typing import Dict

# Configure Gemini API key from environment variable.
# The user should set GOOGLE_API_KEY before running the CLI.
# Example (Linux/Mac): export GOOGLE_API_KEY='YOUR_KEY'
# Example (Windows PowerShell): $env:GOOGLE_API_KEY='YOUR_KEY'

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

_SUMMARY_PROMPT = """
You are a concise news summarizer. Given the following article metadata:
Title: {title}\nSummary: {summary}\nLink: {link}\nPublished: {published}\n\nGenerate a short card (max 2 sentences) that a user can read in a swipeable UI. Also provide three bullet‑point key details if possible.
Return a JSON object with keys: title, summary, details (list of three strings), url, published.
"""

def summarize(item: Dict[str, str]) -> Dict[str, any]:
    """Call Gemini to produce a card JSON for a single article.

    The function builds the prompt, invokes Gemini‑1.5‑pro, and parses the
    response. If Gemini returns malformed JSON, we fall back to a very simple
    copy‑through of the original fields.
    """
    prompt = _SUMMARY_PROMPT.format(
        title=item.get("title", ""),
        summary=item.get("summary", ""),
        link=item.get("link", ""),
        published=item.get("published", ""),
    )
    try:
        model = genai.GenerativeModel("gemini-1.5-pro")
        response = model.generate_content(prompt)
        # Gemini may return JSON text; try to parse it.
        content = response.text.strip()
        return json.loads(content)
    except Exception:
        # Defensive fallback – keep raw fields.
        return {
            "title": item.get("title", "")[:120],
            "summary": item.get("summary", "")[:200],
            "details": [],
            "url": item.get("link", ""),
            "published": item.get("published", ""),
        }
