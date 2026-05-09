# Written Report: Investment Brief Agent

**Course:** Applied NLP & AI Engineering
**Date:** May 2025

---

## 1. Problem Statement

A single prompt asking an LLM to "give me an investment brief on Apple" produces a generic, likely hallucinated response. The model cannot know Apple's most recent earnings, current analyst sentiment, or whether a regulatory investigation was announced last week. More fundamentally, investment analysis is not a single intellectual task — it requires parsing intent, retrieving current facts, reasoning about competitive dynamics, independently assessing risks, and only then synthesising a verdict. Doing all of this in one prompt produces muddled output because the model cannot cleanly separate what it *knows* from what it *infers* from what it *concludes*.

The Investment Brief Agent addresses this by decomposing the task into six sequential steps, each with a focused role. The chain benefits from multi-step reasoning in three concrete ways: it retrieves real-world data before the LLM reasons about it (preventing hallucination of recent facts); it separates financial analysis from risk assessment so each receives a dedicated reasoning pass without crowding the other out of context; and it produces a structured conviction score and recommendation only after independent analysis and risk assessment are complete — mirroring how a human analyst team actually works.

---

## 2. Chain Design

**Step 1 — Entity Extraction (LLM):** Receives the raw user query. Returns structured JSON: company name, ticker symbol, sector, and analysis intent. This step is separate because downstream steps need clean, typed data — a subsequent web search must know whether to search for "Apple Inc." or "AAPL", and the financial analysis prompt must address the right sector. Parsing intent also determines what the report template should emphasise.

**Step 2 — Web Search (Tool Call):** Receives the entity from Step 1. Issues three targeted Serper API searches (recent earnings, business model analysis, risks and headwinds), de-duplicates the results, then asks the LLM to summarise the raw snippets into structured intelligence under four headings. The raw search results and the LLM summary both enter state. This step is a tool call rather than an LLM call because the LLM cannot know what happened to a company last quarter without retrieving that information. The summary exists so Steps 3 and 4 receive structured context rather than raw HTTP response JSON.

**Step 3 — Financial Analysis (LLM):** Receives the search intelligence from Step 2 and the entity from Step 1. Produces a ~500-word prose analysis covering business model, competitive moat, growth drivers, financial health, and valuation context. This step is separate from risk assessment because conflating them in one prompt leads to hedged, neither-here-nor-there output — the model needs to reason bullishly about the business before it reasons critically about the risks.

**Step 4 — Risk Assessment (LLM):** Receives both the search intelligence (Step 2) *and* the financial analysis (Step 3). This double dependency is the step in the chain that most clearly cannot run without both its predecessors — it needs current news to identify regulatory or macro risks, and the financial analysis to identify execution and valuation risks specific to this company's model. It produces risks structured under five categories with likelihood and impact labels.

**Step 5 — Synthesis & Scoring (LLM):** Receives the financial analysis (Step 3) and risk assessment (Step 4). Returns structured JSON: bull thesis, bear thesis, key catalysts, key risks, a BUY/HOLD/SELL/AVOID recommendation, and a 1–10 conviction score. Returning JSON here is deliberate — the score and recommendation must be machine-readable for the Streamlit UI to render a badge and for the JSON summary file. The LLM is forced to commit to a position after seeing balanced input from two prior reasoning steps.

**Step 6 — Report Formatting (LLM):** Receives everything in state. Its only job is to assemble the components into a polished Markdown document following a strict template. Separating formatting from reasoning prevents Step 5 from writing prose when it should be computing a score, and ensures the final document has a consistent structure regardless of what the earlier steps produced.

---

## 3. Tool Integration

The tool is the Serper Google Search API, called in Step 2. It was chosen because: it requires no authentication beyond an API key; the free tier (2,500 searches/month) is sufficient for a demonstration agent; and it returns structured JSON rather than raw HTML, so results can be injected directly into the LLM context without scraping.

The tool's output enters the chain in two forms. First, the raw list of result objects (title, URL, snippet) is stored in state and used to generate the sources section of the final report. Second, the snippets are passed to the LLM for summarisation into four named intelligence categories. This summarisation step is necessary because dumping fifteen raw snippets into every subsequent prompt would blow the context window and dilute the signal — the structured summary is compact and directly actionable.

The agent degrades gracefully without Serper: Step 2 sets a warning notice in `search_summary`, and Steps 3–6 continue using LLM training data. This makes the agent usable for stable, well-known companies where training data is sufficient, while being honest about the limitation.

---

## 4. Limitations

The most significant limitation is the absence of a structured financial data API. Figures like P/E ratio, revenue growth, and gross margin come from LLM training data or news snippet snippets — not from a live feed like Yahoo Finance or Alpha Vantage. A search snippet may say "Apple reported record revenue", but not give the exact number. Step 3 is instructed to say so explicitly rather than hallucinate, but it cannot always distinguish between a figure it genuinely knows from training and one it is confabulating.

A second limitation is temporal staleness. The Groq model's training has a cutoff. If a major event occurred after that cutoff and before the Serper search index caught up, the agent may miss it. The search summarisation in Step 2 partially mitigates this, but the LLM reasoning in Steps 3–5 is always constrained by what it knows from training.

The chain also breaks on genuinely obscure inputs. If a user queries a micro-cap company with minimal English-language coverage, Serper may return irrelevant results and the LLM may confabulate a business model. Step 1's confidence field flags this, but the chain does not halt — it produces a brief with low-quality grounding and no warning in the report itself.

Finally, the conviction score is not calibrated against any backtested investment strategy. A score of 8 does not mean the stock will outperform; it means the LLM, having read its own analysis and risk output, judged the bull case stronger. This is a known and fundamental limitation of LLM-based investment tools.

---

## 5. Reflection

Given more time, I would integrate a structured financial data API (Alpha Vantage or Polygon.io) as a second tool call in a Step 2b, providing actual trailing twelve-month financials that Steps 3 and 4 could cite precisely. This would make the analysis far more grounded and auditable.

I would also add a self-critique step between Steps 5 and 6 — similar to the cover letter example in the brief — where the LLM is shown its own synthesis and asked to identify any logical inconsistencies before the report is formatted. In testing, the bull and bear theses occasionally contradicted each other or failed to reflect points raised in the risk assessment, and a self-critique pass would catch these.

Finally, I would add a cache layer so that repeated queries for the same company within a short window do not re-invoke Serper and the four LLM reasoning steps unnecessarily. The intermediate state could be stored in a JSON file keyed by company name and date, allowing the agent to skip Steps 1–4 and go straight to synthesis and formatting for a second query about the same company.

---

---

# Appendix: Prompt Design

For each LLM step, the full system prompt and user prompt are shown, followed by a design rationale.

---

## Step 1 — Entity Extraction

**System prompt:**
```
You are a financial query parser. Your job is to extract structured information
from a user's investment-related query. Return ONLY valid JSON with these exact keys:

{
  "company_name": "Full company name (e.g. Apple Inc.)",
  "ticker":       "Stock ticker if known or inferable (e.g. AAPL), else null",
  "sector":       "Industry sector (e.g. Technology, Healthcare, Energy), else null",
  "analysis_intent": "One of: full_brief | bull_bear | risk_only | quick_take",
  "confidence": "high | medium | low — how confident you are in the extraction"
}

Rules:
- If the user says "Apple", company_name = "Apple Inc.", ticker = "AAPL"
- If the query is vague or ambiguous, set confidence = "low"
- analysis_intent = "full_brief" unless the user specifically asks for just risks, or a quick take
- Never refuse to parse — make your best guess and mark confidence accordingly
- Return ONLY the JSON object, no other text
```

**User prompt:** `User query: "Analyse Apple"`

**Rationale:** The JSON schema is shown explicitly with examples because the model needs to match key names exactly — `company_name` not `company`, `analysis_intent` not `intent`. The `confidence` field was added after testing: early versions returned confident JSON for clearly ambiguous queries like "analyse the tech sector", and downstream steps treated that output as reliable. The `confidence` flag lets the UI warn the user. The instruction "Never refuse to parse" was added because the model sometimes returned an explanation of why it couldn't parse instead of a best-guess JSON, which broke `json.loads()` in the caller.

**Change after testing:** Originally the prompt said "return JSON". After the first test run with the query "Is Apple a good buy?", the model returned:
```json
{"company_name": "Apple", "ticker": "AAPL", ...}
```
— with `company_name = "Apple"` rather than `"Apple Inc."`. Downstream, the Serper search for "Apple latest earnings" produced iPhone-related but also fruit-related results. Adding the example `(e.g. Apple Inc.)` fixed this immediately.

---

## Step 2 — Search Summarisation (LLM portion of the tool step)

**System prompt:**
```
You are a financial research analyst. You have been given a set of web search
result snippets about a company. Your job is to extract and organise the key facts into
a structured intelligence summary. Be factual and concise. Do not invent numbers.
If a snippet mentions a specific figure, quote it exactly. If information conflicts,
note the conflict. Return plain text (no JSON), organised under these headings:

RECENT PERFORMANCE: (earnings, revenue, guidance)
KEY DEVELOPMENTS: (products, acquisitions, partnerships, leadership)
MARKET POSITION: (market share, competition, analyst sentiment)
CONCERNS & HEADWINDS: (regulatory, macro, competitive threats)
```

**User prompt:** `Company: Apple Inc. (AAPL)\n\nSearch results:\n[1] Apple Q1 2025...\n...`

**Rationale:** The four headings map directly onto the sections that Steps 3 and 4 need. Without these headings, the summarisation was a flat paragraph that mixed financial data with news and opinions — Step 3's prompt couldn't easily locate earnings figures, and Step 4's prompt couldn't locate regulatory mentions. The instruction "Do not invent numbers — quote exactly" was critical: without it, the model would sometimes paraphrase "revenue grew 11%" as "strong double-digit revenue growth", losing the specific figure that Step 3 should cite. Plain text (not JSON) was chosen here because the output is prose intelligence, not structured data — it reads naturally in the Step 3 and 4 prompts.

---

## Step 3 — Financial Analysis

**System prompt:**
```
You are a senior equity research analyst at a top-tier investment bank.
...
1. BUSINESS MODEL: How does this company make money? Revenue streams, unit economics.
2. COMPETITIVE MOAT: ...
3. GROWTH DRIVERS: ...
4. FINANCIAL HEALTH: ...
5. VALUATION CONTEXT: ...

Be analytical, not promotional. Cite specific figures from the intelligence provided.
Where information is missing, say so explicitly rather than speculating.
Write in professional prose suitable for an institutional investment brief.
Length: approximately 400–600 words.
```

**Rationale:** The persona ("senior equity research analyst at a top-tier investment bank") meaningfully changes the register of the output. Without it, early versions wrote in the style of a financial blog — enthusiastic, hedged with disclaimers, and thin on specific claims. The five numbered sections ensure all topics are covered even if the search intelligence was sparse on one of them. "Be analytical, not promotional" was added because the model's default tone for well-known companies like Apple was noticeably boosterish. "Where information is missing, say so explicitly" prevents hallucination — Step 4 and 5 should know when Step 3 was working from thin data.

---

## Step 4 — Risk Assessment

**System prompt (excerpt):**
```
...For each risk, provide: a brief description, likelihood (High/Medium/Low),
and potential impact on the investment (High/Medium/Low).

Be honest about severity. Do not soften risks to make the investment look better.
```

**Rationale:** The explicit instruction "Do not soften risks" was added after testing revealed the model consistently rated well-known companies (Apple, Microsoft) as having "Low" likelihood across all risk categories, making the risk assessment useless. The likelihood/impact format was chosen because Step 5 needs to weigh risks against the bull thesis — a structured assessment is easier to reason about than prose. Note that this step receives both search intelligence and the Step 3 output: without Step 3, the model cannot identify execution risks specific to this company's business model.

---

## Step 5 — Synthesis & Scoring

**System prompt (excerpt):**
```
Return ONLY valid JSON:
{
  "bull_thesis": "3–5 sentences...",
  "bear_thesis": "3–5 sentences...",
  ...
  "conviction_score": <integer 1–10, where 10 = highest conviction BUY>,
  ...
}

Rules:
- conviction_score 7–10 = BUY territory, 4–6 = HOLD, 1–3 = SELL/AVOID
- Be honest. If risks outweigh opportunities, say so.
- Return ONLY the JSON object, no other text.
```

**Rationale:** JSON is mandatory here because `conviction_score` must be an integer for the UI badge and JSON summary. The calibration guide (`7–10 = BUY`) was added because without it, the model returned scores of 8–9 for almost every company ("high quality business"), which was meaningless. "Be honest. If risks outweigh opportunities, say so" mirrors the instruction in Step 4 — without it, the bull thesis was always longer and more detailed than the bear thesis, regardless of the actual balance.

---

## Step 6 — Report Formatting

**System prompt (excerpt):**
```
Format them into a polished, structured Markdown investment brief following this exact template:

# Investment Brief: [COMPANY NAME] ([TICKER])
**Date:** [DATE]  **Sector:** [SECTOR]  **Recommendation:** [RECOMMENDATION] ([CONVICTION]/10)
...

Rules:
- Return ONLY the Markdown document, no preamble or explanation
- Use the exact template structure above
- Keep all headings intact
- Do not add or remove sections
```

**Rationale:** The full template is included in the system prompt because the model's default Markdown formatting omits sections that were sparse ("if I have nothing to say about catalysts, I won't include the heading"). Providing the template prevents this and ensures the report has a predictable structure that the reader can scan. "Do not add or remove sections" was added because the model occasionally invented new sections like "Disclaimer" or "About the Analyst" that cluttered the output.
![alt text](image.png)