# Investment Brief Agent

A multi-step LLM investment research agent built using:

- Groq API (LLM reasoning)
- Serper API (live web search tool)
- Streamlit (UI)

The system chains six sequential reasoning steps and generates a structured investment brief as Markdown and JSON.

Built for the Applied NLP & AI Engineering assignment.

---

# What It Does

The agent answers questions like:

- "Analyse Apple"
- "TSLA bull case"
- "Is Nvidia overvalued?"
- "Give me a risk-only brief on Tesla"

It produces a structured investment brief containing:

- Business analysis
- Risk assessment
- Bull thesis
- Bear thesis
- Key catalysts
- Key risks
- Conviction score (1–10)
- BUY / HOLD / SELL recommendation

---

# Pipeline — 6 Sequential Steps

```text
User Query
    │
    ▼
Step 1 — Entity Extraction [LLM]
    → company name
    → ticker
    → sector
    → analysis intent
    │
    ▼
Step 2 — Web Search Tool [Serper API]
    → live search results
    → recent news
    → analyst commentary
    → earnings information
    │
    ▼
Step 3 — Financial Analysis [LLM]
    → business model
    → moat
    → growth drivers
    → valuation context
    │
    ▼
Step 4 — Risk Assessment [LLM]
    → macro risks
    → competitive risks
    → regulatory risks
    → execution risks
    │
    ▼
Step 5 — Synthesis & Scoring [LLM]
    → bull thesis
    → bear thesis
    → catalysts
    → conviction score
    → recommendation
    │
    ▼
Step 6 — Report Formatting
    → Markdown investment brief
    → JSON structured summary
    │
    ▼
output/
```

Each step is implemented as a separate Python function.

A shared `state` dictionary is passed through the entire chain. Every step reads from the state and writes its output back into the same object.

This makes the chain explicit, traceable, and easy to debug during the live demo.

---

# Setup

## 1. Install Dependencies

```bash
pip install -r requirements.txt
```

---

# API Keys

| Service | Required? | Purpose |
|---|---|---|
| Groq API | Yes | LLM reasoning |
| Serper API | Optional | Live web search |

---

## Groq API

Get your API key from:

https://console.groq.com/keys

---

## Serper API

Get your API key from:

https://serper.dev

The free tier provides enough searches for testing and demos.

Without Serper, the system still runs, but the analysis relies only on the LLM’s prior knowledge instead of live web results.

---

# Environment Variables (Optional)

Instead of entering keys every run:

```bash
export GROQ_API_KEY="your_groq_key"
export SERPER_API_KEY="your_serper_key"
```

---

# Running the Project

## Command Line Version

```bash
python agent.py "Analyse Apple" \
  --groq-key YOUR_GROQ_KEY \
  --serper-key YOUR_SERPER_KEY
```

---

## Example Queries

```bash
python agent.py "Analyse Nvidia"
python agent.py "Tesla bear case"
python agent.py "Is Amazon overvalued?"
python agent.py "Microsoft AI strategy"
```

---

## Streamlit Web UI

```bash
streamlit run app.py
```

Then open:

```text
http://localhost:8501
```

Enter:
- Groq API key
- Serper API key
- investment query

Then click:

```text
Generate Investment Brief
```

---

# Output Files

Generated reports are automatically saved inside:

```text
output/
```

Files generated:

| File | Description |
|---|---|
| `{company}_brief.md` | Human-readable Markdown report |
| `{company}_summary.json` | Structured machine-readable summary |

---

# Example JSON Output

```json
{
  "company": "Apple Inc.",
  "ticker": "AAPL",
  "sector": "Technology",
  "recommendation": "BUY",
  "conviction_score": 8,
  "time_horizon": "medium_term",
  "one_liner": "Apple maintains strong ecosystem lock-in and services growth.",
  "steps_completed": [
    "step1_entity_extraction",
    "step2_web_search",
    "step3_financial_analysis",
    "step4_risk_assessment",
    "step5_synthesis",
    "step6_format_report"
  ],
  "errors": []
}
```

---

# Shared State Design

The entire chain revolves around one shared Python dictionary:

```python
state = {}
```

Every step:
- receives the current state
- reads previous outputs
- adds new outputs
- returns the updated state

This design makes:
- dependencies explicit
- debugging easier
- failures traceable
- chaining transparent during demos

---

# Tool Integration

The project uses the Serper API as an external tool call.

Step 2 performs live web retrieval before any downstream reasoning occurs.

The search results are:
1. collected
2. deduplicated
3. summarised
4. inserted into the shared state

Subsequent steps rely on this retrieved intelligence.

This prevents the LLM from relying entirely on stale training data.

---

# Failure Handling

## Serper Failure

If Serper fails or returns no results:
- the error is logged
- fallback summary text is used
- downstream steps still execute

The chain degrades gracefully instead of crashing.

---

## JSON Parse Failure

If Step 5 returns invalid JSON:
- default recommendation is used
- conviction score falls back to 5
- the error is recorded

---

## API Failure

All API exceptions are appended to:

```python
state["errors"]
```

This allows debugging during the demo.

---

# Project Structure

```text
investment-agent/
├── agent.py
├── app.py
├── requirements.txt
├── README.md
└── output/
```

| File | Purpose |
|---|---|
| `agent.py` | Backend pipeline logic + Groq calls |
| `app.py` | Streamlit frontend UI |
| `requirements.txt` | Python dependencies |
| `output/` | Generated reports |

---

# Technical Design Decisions

## No Frameworks

The project intentionally avoids:
- LangChain
- LlamaIndex
- agent frameworks

The chain is implemented manually using plain Python functions and a shared dictionary.

This keeps the reasoning pipeline fully transparent.

---

## Explicit Chaining

Each step is isolated into a separate function.

This improves:
- modularity
- debugging
- explainability
- demo clarity

---

## Structured Outputs

Steps 1 and 5 request structured JSON outputs from the LLM.

This ensures:
- predictable parsing
- stable downstream chaining
- explicit intermediate representations

---

# Common Errors

## 401 Unauthorized

Invalid or expired Groq API key.

---

## 429 Rate Limit

Groq free-tier quota exceeded.

---

## requests.exceptions.ConnectionError

Network issue or API endpoint unavailable.

---

## Serper returns no results

The company may be ambiguous.

Try including the ticker symbol.

Example:

```text
Apple AAPL
```

instead of:

```text
Apple
```

---
## Chaining Architecture

Each pipeline stage is implemented as an independent Python function.

Every step:
1. receives the shared `state` dictionary
2. reads outputs from previous steps
3. writes new outputs back into state
4. returns the updated state

This explicit chaining structure makes intermediate reasoning traceable and avoids hidden framework abstractions.

# Limitations

- The system can hallucinate financial details if Serper search is disabled.
- No dedicated market-data API is used, so numbers are not guaranteed to be real-time.
- Conviction scoring is heuristic and generated by the LLM.
- Search quality depends heavily on available public web results.
- Smaller or private companies may produce weak search intelligence.
- The project is designed for educational use only and is not financial advice.

---

# Future Improvements

If given more development time, the following improvements would be added:

- Yahoo Finance / Alpha Vantage integration
- retrieval caching
- self-critique verification step
- multi-agent debate stage
- citation grounding
- portfolio comparison mode
- streaming intermediate outputs

---

# Educational Disclaimer

This project is an educational demonstration of multi-step LLM chaining, tool integration, and structured reasoning pipelines.

It should not be used for real investment decisions.