# MarketSignal AI 2.0

**"Remember the Market. Anticipate the Next Move."**

A competitive intelligence agent that monitors and remembers competitor activities over time,
built with **Hindsight persistent memory** and **Groq**, presented as a professional Streamlit
dashboard. Built for **HackwithHyderabad 4.0** — Product & Strategy category.

> All companies, events, prices and metrics in this project are **fictional demonstration data**.
> Nothing here is real market information or verified news.

## The problem

Ordinary weekly competitor monitoring misses the patterns that only appear across six months of
activity. MarketSignal AI 2.0 is an AI agent that **remembers, learns and improves through previous
interactions** using persistent Hindsight memory — so it can answer not just "what are competitors
doing," but "what have they done before, what are they likely to do next, and how should we respond."

## Core capability: Hindsight memory

MarketSignal AI 2.0 uses Hindsight (by Hindsight AI, formerly Vectorize) as its **core persistent
memory system**. Competitor events, user preferences, past interactions, feedback and prediction
outcomes are stored in isolated Hindsight memory banks and recalled during analysis — so the agent
gets smarter the more you use it.

## Features

- **Executive Dashboard** — competitors tracked, events recorded, recent strategic changes,
  emerging threats, business opportunities, activity trends, AI-generated briefing
- **Competitor Intelligence** — profiles, pricing history, feature launches, hiring, marketing,
  add new competitors and events
- **Intelligence Timeline** — interactive chronological timeline, 6–12 months of activity,
  filter by competitor/category/date, connected patterns
- **AI Strategy Analyst** — natural-language questions with evidence-grounded answers
- **Prediction Center** — predict competitor moves, track pending/confirmed/incorrect,
  real performance from resolved predictions only
- **Strategy Simulator** — hypothetical business scenarios (clearly labeled hypothetical)
- **Memory Explorer** — inspect actual retrieved memories, search, categories, sources
- **Memory Comparison (ON vs OFF)** — side-by-side demonstration of how Hindsight changes answers
- **Smart Alerts** — pricing changes, hiring surges, launches, emerging threats
- **Report Generator** — professional HTML reports with charts + CSV export
- **Competitor DNA** — behavioral profiles from historical evidence
- **Early Warning System** — event sequences that may signal upcoming moves

## Tech stack

- Python 3.14, Streamlit 1.68
- Hindsight (persistent memory, `hindsight-client` SDK)
- Groq (LLM; recommended `openai/gpt-oss-120b`, `qwen/qwen3-32b`)
- Pandas, Plotly (charts)
- SQLite (local app metadata only — never a substitute for Hindsight)
- python-dotenv, requests, pytest

## Windows shortcut

Extract the complete folder. Run **Start-MarketSignal.cmd**. The launcher prefers the
virtual environment and configuration in this folder. On the original Windows setup
it can reuse the virtual environment and read the existing configuration from
`%USERPROFILE%\OneDrive\Documents\Competitive-Intelligence-AI\Competitive-Intelligence-AI`.
The app keeps a fresh local database in this folder. No secrets or databases are shipped.

Use **Settings** to test both services before the demo. The sidebar reports configuration
only. Run the ingestion step once if you need the bundled events in your banks. This
sends demo data to Hindsight and may consume credits. The timeline, filters and reports
work locally. Set `APP_OFFLINE_MODE=true` to block external calls. Memory OFF still
uses Groq when online, without reading or writing Hindsight. Memory ON reports retrieval
errors and never silently switches modes.

This is a single-user local demo. Use separate banks and a separate working folder for
each independent user. Do not expose the server publicly. For local checks run
`python -m pytest -q` from the project folder. The tests use synthetic replies and
temporary databases. A passing suite does not verify live API access.

## Quick start

### 1. Prerequisites
- Python 3.11+
- A Hindsight API key from https://ui.hindsight.ai
- A Groq API key from https://console.groq.com/keys

### 2. Install
```powershell
# Clone / extract this repo
cd MarketSignal

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
python -m pip install -r requirements.txt
```

### 3. Configure
Copy `.env.example` to `.env` and fill in your keys:
```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Edit .env and add HINDSIGHT_API_KEY, GROQ_API_KEY, etc.
```
> **Never commit `.env`.** It is already in `.gitignore`. API keys must not be pasted into chat,
> logs, screenshots or GitHub.

### 4. Ingest memory (run once)
```powershell
python scripts/ingest.py
```
This loads the fictional demo dataset (5 competitors, 150 events) into Hindsight. Stable document
IDs make re-ingestion idempotent — no duplicate memories.

### 5. Run
```powershell
.\venv\Scripts\python.exe -m streamlit run app.py
```
Open the Local URL printed in the terminal (usually http://localhost:8501).

## Demonstration workflow

The highlight is the **Memory Comparison** page:
1. Ask "What will Nimbus do next quarter?" with Memory OFF
2. Enable Hindsight and ask the same question
3. Show retrieved historical events and patterns
4. Store a user preference ("interested in enterprise pricing and AI launches")
5. Restart / new session — the agent remembers the preference
6. Add a new competitor event — watch the prediction change
7. Generate a competitive intelligence report

## Project structure

```
app.py                          # Streamlit entry point + navigation
Start-MarketSignal.cmd          # Windows launcher
frontend/
  components.py                 # Design system + shared components
  styles/
    theme.css                   # Custom Streamlit theme styling
  pages/*.py                    # 11 navigation pages
backend/
  config.py                     # Env loading, connection diagnostics (no secrets logged)
  models.py                     # Shared data models
  clients/
    hindsight_client.py         # Official hindsight-client wrapper (retain/recall/reflect)
    groq_client.py              # Groq with retry and model availability checks
  storage/
    db.py                       # SQLite local metadata (predictions, alerts, reports)
    memory.py                   # High-level memory operations (A–F categories)
    data_loader.py              # Dataset + CSV ingestion with duplicate prevention
  services/
    analyst.py                  # AI strategy analyst with evidence-grounded answers
    predictor.py                # Prediction center + performance (resolved only)
    patterns.py                 # Competitor DNA + connected patterns
    simulator.py                # Strategy simulator (hypothetical)
    early_warning.py            # Early warning signals
    reporter.py                 # HTML + CSV report generation
data/
  competitors.json              # 5 fictional competitors
  events.json                   # 150 fictional historical events
  company_profile.json          # User profile
  feedback.json                 # Seed feedback
scripts/
  ingest.py                     # One-time dataset ingestion into Hindsight
  generate_dataset.py           # Reproducible demo dataset generator
  agent.py                      # Standalone CLI helper script
tests/
  test_core.py                  # Backend logic and database checks
  test_layout.py                # Overview cards, filters, and UI state checks
  test_prompt_size.py           # Prompt byte-budget and retry checks
  test_workflow.py              # UI, SDK request structure, comparison and failure checks
reports/                        # Created on demand for HTML/CSV exports
marketsignal.db                 # Created on demand for SQLite local metadata
```

## Data integrity

- All 5 competitors and 150 events are **synthetic/fictional** and labeled as such.
- Manual entry and CSV import are for synthetic demo events. Use fictional examples only.
- Optional RSS/public ingestion is not wired by default.
- API keys are never logged, printed or committed.

## License

MIT — see the Hindsight project license. This hackathon submission is provided for
demonstration purposes.
