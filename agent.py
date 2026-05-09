import os
import json
import time
import argparse
import requests

from pathlib import Path
from datetime import datetime


# CONFIG

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"

SERPER_API_URL = "https://google.serper.dev/search"

OUTPUT_DIR = Path("output")


# STATE

def init_state(raw_input: str):

    return {
        "raw_input": raw_input,
        "timestamp": datetime.now().isoformat(),

        "company_name": None,
        "ticker": None,
        "sector": None,
        "analysis_intent": None,
        "confidence": None,

        "search_results": [],
        "search_summary": None,
        "sources": [],

        "financial_analysis": None,
        "risk_assessment": None,

        "bull_thesis": None,
        "bear_thesis": None,

        "recommendation": None,
        "conviction_score": None,

        "key_catalysts": [],
        "key_risks_summary": [],

        "time_horizon": None,
        "one_liner": None,

        "final_report_md": None,
        "final_summary_json": None,

        "steps_completed": [],
        "errors": []
    }


# LLM CALL

def call_groq(system_prompt,
              user_prompt,
              groq_key,
              expect_json=False,
              temperature=0.3):

    headers = {
        "Authorization": f"Bearer {groq_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": GROQ_MODEL,
        "temperature": temperature,
        "messages": [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]
    }

    response = requests.post(
        GROQ_API_URL,
        headers=headers,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    return data["choices"][0]["message"]["content"]


# WEB SEARCH

def web_search(query, serper_key):

    headers = {
        "X-API-KEY": serper_key,
        "Content-Type": "application/json"
    }

    payload = {
        "q": query,
        "num": 5
    }

    response = requests.post(
        SERPER_API_URL,
        headers=headers,
        json=payload
    )

    data = response.json()

    results = []

    for item in data.get("organic", []):

        results.append({
            "title": item.get("title"),
            "link": item.get("link"),
            "snippet": item.get("snippet")
        })

    return results


# STEP 1

def step1_extract_entity(state, groq_key):

    system = """
Extract:
- company_name
- ticker
- sector

Return valid JSON only.
"""

    result = call_groq(
        system,
        state["raw_input"],
        groq_key
    )

    try:

        parsed = json.loads(result)

        state["company_name"] = parsed.get("company_name")
        state["ticker"] = parsed.get("ticker")
        state["sector"] = parsed.get("sector")

    except:

        state["company_name"] = state["raw_input"]

    state["steps_completed"].append("step1")

    return state


# STEP 2

def step2_web_search(state, serper_key, groq_key):

    company = state["company_name"]

    queries = [
        f"{company} latest earnings",
        f"{company} stock analysis",
        f"{company} risks"
    ]

    all_results = []

    for q in queries:

        results = web_search(q, serper_key)

        all_results.extend(results)

        time.sleep(0.2)

    state["search_results"] = all_results

    snippets = "\n\n".join([
        r["snippet"]
        for r in all_results
    ])

    summary = call_groq(
        "Summarise investment intelligence.",
        snippets,
        groq_key
    )

    state["search_summary"] = summary

    state["steps_completed"].append("step2")

    return state


# STEP 3

def step3_financial_analysis(state, groq_key):

    prompt = f"""
Company:
{state['company_name']}

Research:
{state['search_summary']}
"""

    result = call_groq(
        "Provide financial analysis.",
        prompt,
        groq_key
    )

    state["financial_analysis"] = result

    state["steps_completed"].append("step3")

    return state


# STEP 4

def step4_risk_assessment(state, groq_key):

    prompt = f"""
Company:
{state['company_name']}

Analysis:
{state['financial_analysis']}
"""

    result = call_groq(
        "Provide investment risk assessment.",
        prompt,
        groq_key
    )

    state["risk_assessment"] = result

    state["steps_completed"].append("step4")

    return state


# STEP 5

def step5_synthesis(state, groq_key):

    prompt = f"""
Financial Analysis:
{state['financial_analysis']}

Risk Assessment:
{state['risk_assessment']}
"""

    result = call_groq(
        "Provide final recommendation.",
        prompt,
        groq_key
    )

    state["recommendation"] = result

    state["conviction_score"] = 7

    state["steps_completed"].append("step5")

    return state


# STEP 6

def step6_format_report(state, groq_key):

    report = f'''
# Investment Brief

## Company
{state["company_name"]}

## Recommendation
{state["recommendation"]}

## Financial Analysis
{state["financial_analysis"]}

## Risk Assessment
{state["risk_assessment"]}
'''

    state["final_report_md"] = report

    state["final_summary_json"] = {
        "company": state["company_name"],
        "recommendation": state["recommendation"]
    }

    state["steps_completed"].append("step6")

    return state


# SAVE

def save_outputs(state):

    OUTPUT_DIR.mkdir(exist_ok=True)

    slug = state["company_name"].lower().replace(" ", "_")

    md_path = OUTPUT_DIR / f"{slug}.md"

    json_path = OUTPUT_DIR / f"{slug}.json"

    md_path.write_text(state["final_report_md"])

    json_path.write_text(
        json.dumps(
            state["final_summary_json"],
            indent=2
        )
    )

    return md_path, json_path