# AI Agents Capstone – News Summarizer (CLI only)

## Overview
This repository implements a **multi‑agent CLI** that fetches three streams of news – global, local (Malaysia), and niche (user‑specified interests) – and synthesises them into concise, swipe‑card JSON objects.

* **Curators** – three simple functions that call public news APIs and return raw JSON strings.
* **SynthesizerAgent** – an ADK node that receives the raw JSON, uses **Gemini 1.5‑pro** (via the `google‑generativeai` SDK) to summarise each article into a compact card, and returns a JSON list of cards.
* **CLI entry‑point** – `backend/news_cli.py` wires everything together, prints the final JSON payload, and can be invoked with optional `--region` and `--interests` arguments.

The project satisfies the Kaggle *AI Agents: Intensive Vibe‑Coding Capstone* requirements:
- **Executable agent** – run `python backend/news_cli.py`.
- **Multi‑agent design** – three curators + a synthesiser node.
- **Public code** – ready to push to GitHub.
- **Write‑up & demo** – this README serves as the write‑up; a short screen‑recording of the CLI execution can be added to the Kaggle submission.

## Setup
1. **Clone the repo** and install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. **Obtain a Gemini API key** from the Google AI Studio console.
3. **Expose the key** to the process:
   - **Linux/macOS**: `export GOOGLE_API_KEY='YOUR_KEY'`
   - **Windows PowerShell**: `$env:GOOGLE_API_KEY='YOUR_KEY'`
4. **Run the CLI**:
   ```bash
   python backend/news_cli.py \
       --region Malaysia \
       --interests "League of Legends,Football"
   ```
   The script prints a prettified JSON object with a top‑level `cards` array.

## Project Structure
```
capstone-project/
├─ backend/
│  ├─ agents/
│  │   ├─ curators.py      # fetches raw news
│  │   └─ synthesizer.py   # ADK node, uses Gemini summariser
│  ├─ llm/
│  │   └─ gemini_summarizer.py  # wrapper around Gemini API
│  └─ news_cli.py        # CLI entry point
├─ tests/
│  └─ test_synthesizer.py
├─ requirements.txt
└─ README.md
```

## Testing
Run the unit tests with:
```bash
pytest -q
```
A basic test verifies that the synthesiser returns cards with the required fields (`id`, `title`, `summary`, `details`, `url`, `published`, `category`).

## Submission Checklist
- [x] **Code repository** (public on GitHub).
- [x] **Write‑up** – this README.
- [x] **Video demo** – record a terminal session running the CLI and showing the JSON output.
- [ ] **Hosted demo (optional)** – you may provide a Colab notebook that runs the CLI.

Feel free to customize the CLI arguments or extend the curators for additional news sources.

# News-Summary Agent — User Guide

A multi-agent CLI that curates **global**, **local (Malaysia)**, and your own
**interest-based** news into short, swipe-card-style summaries.

---

## 1. What this does

You type a plain-English request like:

```
malaysia news recently
sports and technology news
```

...and the agent:
1. Figures out which region and interest topics you meant
2. Fetches real news from RSS feeds and/or NewsAPI
3. Summarizes each article into a short card using Gemini
4. Shows you up to 5 cards, prioritizing what you actually asked for

---

## 2. One-time setup

### 2.1 Install dependencies
```bash
cd capstone-project/backend
pip install -r requirements.txt
```

### 2.2 Get your API keys

You need two free keys:

| Key | Where to get it | Used for |
|---|---|---|
| `GOOGLE_API_KEY` | [Google AI Studio](https://aistudio.google.com/) | Summarizing articles with Gemini |
| `NEWS_API_KEY` | [newsapi.org/register](https://newsapi.org/register) | Fetching real news for your interests (100 free requests/day) |

### 2.3 Add them to your `.env` file

Create a file named exactly `.env` in the **project root** (`capstone-project/.env`,
next to `README.md` — NOT inside `backend/`):

```
GOOGLE_API_KEY=your_google_key_here
NEWS_API_KEY=your_newsapi_key_here
```

No quotes, no spaces around the `=`.

---

## 3. Running the agent

### Option A — Interactive mode (recommended for first-time use)
```bash
cd capstone-project/backend
python interactive_demo.py
```
Then just type requests, one per line:
```
Enter your news request: malaysia news
Enter your news request: technology news
Enter your news request: sports and health news
Enter your news request: exit
```

### Option B — One-off natural-language query
```bash
python run_natural.py "malaysia news recently"
python run_natural.py "sports and technology news" --max 8
```

### Option C — Explicit CLI flags
```bash
python news_cli.py --region Malaysia --interests "Football,League of Legends"
```

### Option D — Run as a local API server
```bash
uvicorn backend.main:app --reload
```
Then visit:
```
http://127.0.0.1:8000/digest?region=Malaysia&interests=Football,Technology
```

---

## 4. How to phrase your requests

| You want... | Type this |
|---|---|
| Malaysia-specific news | `malaysia news`, `malaysia news recently` |
| A specific topic | `sports news`, `technology news`, `health news` |
| Multiple topics | `technology and health news` |
| General world news, no filter | just `news` or `global news` |

Recognized topic categories get the most reliable results:
`sports`, `technology`, `health`, `business`, `entertainment`, `science`, `general`
(plus synonyms like `tech`, `football`, `movies`, `finance`).

Other interest words (e.g. a game or hobby name) still work, but results may be
less tightly filtered since they go through a broader search instead of a
curated category feed.

---

## 5. Understanding the output

Each card looks like:
```
--- News 1 ---
Title    : ...
Summary  : ...
Source   : https://...
Published: 2026-07-03T08:45:34Z
```

If you ever see a title starting with `[SIMULATED]` or `[SAMPLE]`, it means
all live sources failed for that request (rare, but can happen if NewsAPI's
daily quota is used up or a feed is temporarily down) — the labeled fallback
data is not real news.

---

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Only sample/placeholder data shows up | `NEWS_API_KEY` not loaded, or all feeds down | Check `.env` is in the project root; check terminal for `[search_news]`/`[fetch_rss]` warning lines — they tell you exactly which step failed |
| Same news every time regardless of what you type | Stale results / crowding-out ordering issue | Make sure you're on the latest `interactive_demo.py` / `run_natural.py` |
| `ModuleNotFoundError` | Missing dependency | Re-run `pip install -r requirements.txt` inside `backend/` |
| Old behavior persists after updating files | Stale bytecode cache | Delete all `__pycache__` folders and rerun |

---

## 7. Saving your preferences & bookmarks (via MCP tools)

The agent also exposes tools (through `mcp_server.py`) to save your default
region/interests and bookmark articles for later:
- `save_user_preferences(region, interests)` — remembers your defaults
- `save_bookmark(card_id, title, summary, url, category)` — saves an article
- `get_bookmarks()` — lists everything you've saved

These are stored locally in `backend/data/user_prefs.json` and
`backend/data/bookmarks.json`.

