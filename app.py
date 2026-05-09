import os
import sys
import time
import json
import streamlit as st

from pathlib import Path

# Allow local imports
sys.path.insert(0, str(Path(__file__).parent))

from agent import (
    init_state,
    step1_extract_entity,
    step2_web_search,
    step3_financial_analysis,
    step4_risk_assessment,
    step5_synthesis,
    step6_format_report,
    save_outputs
)


# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="Investment Brief Agent",
    page_icon="📈",
    layout="wide"
)


# ─────────────────────────────────────────────
# HEADER
# ─────────────────────────────────────────────

st.title("📈 Investment Brief Agent")

st.caption(
    "6-step chained Groq pipeline with live web search"
)


# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────

with st.sidebar:

    st.header("Configuration")

    groq_key = st.text_input(
        "Groq API Key",
        value=os.environ.get("GROQ_API_KEY", ""),
        type="password"
    )

    serper_key = st.text_input(
        "Serper API Key",
        value=os.environ.get("SERPER_API_KEY", ""),
        type="password"
    )

    st.divider()

    st.markdown("""
### Pipeline Steps

1. Entity Extraction  
2. Web Search Tool  
3. Financial Analysis  
4. Risk Assessment  
5. Synthesis & Scoring  
6. Report Formatting  
""")

    st.divider()

    st.markdown("""
### Example Queries

- Analyse Apple
- Nvidia bull case
- Tesla risks
- Is Amazon overvalued?
- Microsoft long-term outlook
""")


# ─────────────────────────────────────────────
# MAIN INPUT
# ─────────────────────────────────────────────

query = st.text_input(
    "Investment Query",
    placeholder="Analyse Apple"
)

run_btn = st.button("Generate Investment Brief")


# ─────────────────────────────────────────────
# PIPELINE EXECUTION
# ─────────────────────────────────────────────

if run_btn:

    # ─────────────────────────────────────────
    # VALIDATION
    # ─────────────────────────────────────────

    if not groq_key:
        st.error("Please enter a Groq API key")
        st.stop()

    if not query:
        st.error("Please enter an investment query")
        st.stop()

    # ─────────────────────────────────────────
    # INITIALISE SHARED STATE
    # ─────────────────────────────────────────

    state = init_state(query)

    progress_bar = st.progress(0)

    status_box = st.empty()

    live_debug = st.empty()

    # ─────────────────────────────────────────
    # PIPELINE STEPS
    # ─────────────────────────────────────────

    steps = [

        (
            "Step 1 — Entity Extraction",
            lambda s: step1_extract_entity(
                s,
                groq_key
            )
        ),

        (
            "Step 2 — Web Search",
            lambda s: step2_web_search(
                s,
                serper_key,
                groq_key
            )
        ),

        (
            "Step 3 — Financial Analysis",
            lambda s: step3_financial_analysis(
                s,
                groq_key
            )
        ),

        (
            "Step 4 — Risk Assessment",
            lambda s: step4_risk_assessment(
                s,
                groq_key
            )
        ),

        (
            "Step 5 — Synthesis & Scoring",
            lambda s: step5_synthesis(
                s,
                groq_key
            )
        ),

        # IMPORTANT:
        # step6_format_report REQUIRES groq_key
        (
            "Step 6 — Report Formatting",
            lambda s: step6_format_report(
                s,
                groq_key
            )
        )
    ]

    # ─────────────────────────────────────────
    # RUN PIPELINE
    # ─────────────────────────────────────────

    try:

        for idx, (label, fn) in enumerate(steps):

            status_box.info(f"Running {label}...")

            state = fn(state)

            progress_bar.progress(
                (idx + 1) / len(steps)
            )

            live_debug.json({

                "steps_completed":
                    state["steps_completed"],

                "company":
                    state.get("company_name"),

                "ticker":
                    state.get("ticker"),

                "recommendation":
                    state.get("recommendation"),

                "conviction_score":
                    state.get("conviction_score"),

                "errors":
                    state["errors"]

            })

            time.sleep(0.2)

        # Save files
        md_path, json_path = save_outputs(state)

        status_box.success(
            "Pipeline completed successfully"
        )

    except Exception as e:

        st.error(f"Pipeline failed: {e}")

        st.stop()


    # ─────────────────────────────────────────
    # RESULTS HEADER
    # ─────────────────────────────────────────

    st.divider()

    st.subheader("Final Recommendation")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "Recommendation",
            state.get("recommendation", "N/A")
        )

    with col2:

        st.metric(
            "Conviction",
            f"{state.get('conviction_score', 'N/A')}/10"
        )

    with col3:

        st.metric(
            "Sector",
            state.get("sector", "Unknown")
        )

    if state.get("one_liner"):

        st.info(state["one_liner"])

    st.divider()


    # ─────────────────────────────────────────
    # TABS
    # ─────────────────────────────────────────

    tab1, tab2, tab3, tab4 = st.tabs([

        "Markdown Report",
        "JSON Summary",
        "Pipeline State",
        "Errors"

    ])


    # ─────────────────────────────────────────
    # TAB 1 — MARKDOWN REPORT
    # ─────────────────────────────────────────

    with tab1:

        st.markdown(
            state["final_report_md"]
        )

        st.download_button(
            label="Download Markdown Report",
            data=state["final_report_md"],
            file_name=f"{state['company_name']}_brief.md",
            mime="text/markdown"
        )


    # ─────────────────────────────────────────
    # TAB 2 — JSON SUMMARY
    # ─────────────────────────────────────────

    with tab2:

        st.json(
            state["final_summary_json"]
        )

        st.download_button(
            label="Download JSON Summary",
            data=json.dumps(
                state["final_summary_json"],
                indent=2
            ),
            file_name=f"{state['company_name']}_summary.json",
            mime="application/json"
        )


    # ─────────────────────────────────────────
    # TAB 3 — FULL STATE DEBUG
    # ─────────────────────────────────────────

    with tab3:

        st.markdown(
            "### Shared State Object"
        )

        st.json(state)


    # ─────────────────────────────────────────
    # TAB 4 — ERRORS
    # ─────────────────────────────────────────

    with tab4:

        if state["errors"]:

            for err in state["errors"]:

                st.error(err)

        else:

            st.success(
                "No errors recorded"
            )


# ─────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────

st.divider()

st.caption(
    "Educational project demonstrating multi-step LLM chaining with Groq + Serper."
)