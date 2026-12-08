"""Streamlit chat UI.  Run:  uv run streamlit run app.py"""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from agent.loop import Agent
from agent.tools import REGIONS, _as_of, rank_airports
from scoring.rank import KPIS, load_config

st.set_page_config(page_title="Airport Investment Agent", page_icon="✈️", layout="wide")

EXAMPLES = [
    "Which airports in New England are strong candidates for terminal expansion?",
    "Compare LA and Santa Ana airport congestion levels.",
    "What is the percentage of long haul flights out of Anchorage airport?",
    "What is the unmet flight demand in SFO airport and why?",
]

if "agent" not in st.session_state:
    st.session_state.agent = Agent()
    st.session_state.messages = []  # {"role", "content", "calls", "note", "provider"}
agent: Agent = st.session_state.agent


def transcribe(audio_bytes: bytes) -> str | None:
    """Voice input: Gemini transcribes the recording (same free key, no extra package)."""
    if agent.mode != "gemini":
        st.warning("Voice needs the Gemini provider (GEMINI_API_KEY in .env).")
        return None
    from google.genai import types
    llm = agent.llm
    resp = llm.client.models.generate_content(
        model=llm.model,
        contents=[types.Part.from_bytes(data=audio_bytes, mime_type="audio/wav"),
                  "Transcribe this question about US airports exactly. Return only the transcript."],
    )
    return (resp.text or "").strip() or None


def ask(question: str) -> None:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.spinner("Calling tools…"):
        a = agent.ask(question)
    st.session_state.messages.append({"role": "assistant", "content": a.text, "calls": a.tool_calls,
                                      "note": a.note, "provider": a.provider})


# ---------- sidebar ----------
with st.sidebar:
    st.header("Airport Investment Agent")
    mode_label = {"gemini": "Gemini (free tier)", "claude": "Claude", "none": "Keyword mode (no AI)"}[agent.mode]
    st.markdown(f"**Model:** {mode_label}")
    if agent.setup_error:
        st.caption(agent.setup_error)
    st.markdown(f"**Data:** {_as_of()}")
    st.divider()
    st.markdown("**Try an exam question**")
    for q in EXAMPLES:
        if st.button(q, use_container_width=True):
            ask(q)
    st.divider()
    if st.button("New conversation", use_container_width=True):
        st.session_state.agent = Agent()
        st.session_state.messages = []
        st.rerun()
    st.caption("Every number comes from deterministic tools over public BTS, OurAirports and Census data; "
               "the model only chooses tools and explains results.")

chat_col, side_col = st.columns([3, 2], gap="large")

# ---------- chat ----------
with chat_col:
    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("note"):
                st.caption(f"⚠ {m['note']}")
            if m.get("calls"):
                st.caption("Tools: " + ", ".join(c["name"] for c in m["calls"]))
    if not st.session_state.messages:
        st.info("Ask about US airports: rank candidates in a region, compare congestion, long-haul share, "
                "unmet demand, or how the score works. Follow-up questions keep the context.")

    audio = st.audio_input("Or ask by voice")
    if audio is not None and st.session_state.get("last_audio") != audio.file_id:
        st.session_state.last_audio = audio.file_id
        text = transcribe(audio.getvalue())
        if text:
            ask(text)
            st.rerun()

    if prompt := st.chat_input("Ask a question or a follow-up…"):
        ask(prompt)
        st.rerun()

# ---------- evidence + leaderboard ----------
with side_col:
    tab_ev, tab_lb = st.tabs(["Evidence for last answer", "Leaderboard"])

    with tab_ev:
        last = next((m for m in reversed(st.session_state.messages) if m["role"] == "assistant"), None)
        if not last or not last.get("calls"):
            st.caption("The tools the agent called, their sources and caveats appear here.")
        else:
            for c in last["calls"]:
                res = c["result"] or {}
                with st.expander(f"{c['name']}({json.dumps(c['args'])})", expanded=False):
                    if res.get("error"):
                        st.error(res["error"])
                    st.markdown(f"**Data period:** {res.get('as_of', 'n/a')}")
                    if res.get("source"):
                        st.markdown("**Sources:** " + "; ".join(res["source"]))
                    for cav in res.get("caveats", []):
                        st.markdown(f"- {cav}")
                    st.json(res.get("data"), expanded=False)

    with tab_lb:
        cfg = load_config()
        st.caption("Re-rank with your own weights. Deterministic: no model involved.")
        region = st.selectbox("Region", ["All US", *sorted(r.title() for r in REGIONS)])
        hub = st.selectbox("Hub size", ["Any", "large", "medium", "small", "nonhub"])
        weights = {k: st.slider(k.replace("_", " ").capitalize(), 0, 50, int(cfg.weights[k]), key=f"w_{k}")
                   for k in KPIS}
        if sum(weights.values()) == 0:
            st.warning("Set at least one weight above zero.")
        else:
            out = rank_airports(region=None if region == "All US" else region,
                                hub=None if hub == "Any" else hub, weights=weights, top_n=15)
            rows = out["data"] or []
            if rows:
                df = pd.DataFrame(rows)[["iata", "name", "hub", "score", "confidence", "pax_12m",
                                         "pax_cagr_3y", "load_factor", "avg_taxi_out"]]
                df = df.rename(columns={"pax_12m": "passengers", "pax_cagr_3y": "growth/yr",
                                        "load_factor": "load factor", "avg_taxi_out": "taxi-out min"})
                st.dataframe(df, hide_index=True, use_container_width=True, column_config={
                    "growth/yr": st.column_config.NumberColumn(format="percent"),
                    "load factor": st.column_config.NumberColumn(format="percent"),
                    "passengers": st.column_config.NumberColumn(format="compact"),
                    "taxi-out min": st.column_config.NumberColumn(format="%.1f"),
                })
            for cav in out["caveats"]:
                st.caption(cav)
