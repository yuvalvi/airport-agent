"""Streamlit chat UI.  Run:  uv run streamlit run app.py"""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from agent.loop import Agent
from agent.tools import REGIONS, _as_of, rank_airports
from scoring.rank import KPIS, load_config

st.set_page_config(page_title="Airport Investment Agent", page_icon="✈️", layout="wide")

# Wide markdown tables scroll inside their own column instead of spilling over the evidence panel.
st.markdown("""<style>
[data-testid="stColumn"] { min-width: 0; }
/* Chat box fills the space between the top bar and the pinned input. */
/* 4rem top bar + ~130px pinned input bar: the rest of the window is for the chat. */
.st-key-chatbox { flex: 0 0 auto !important; height: calc(100vh - 4rem - 150px); min-height: 200px;
                  overflow-y: auto; flex-wrap: nowrap; }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 4rem; padding-bottom: 0; }
/* The side panel scrolls on its own too, so the page itself never needs to. */
.st-key-sidepanel { flex: 0 0 auto !important; height: calc(100vh - 4rem - 150px); overflow-y: auto;
                    flex-wrap: nowrap; font-size: 0.85rem; }
/* Each panel scrolls on its own: reaching the end of one doesn't hand the wheel to the page. */
.st-key-chatbox, .st-key-sidepanel { overscroll-behavior: contain; }
/* The panels are sized to the window, so the page itself never needs to scroll (tiny windows excepted). */
@media (min-height: 450px) { main.stMain { overflow: hidden; } }
.st-key-sidepanel [data-testid="stMarkdownContainer"] p,
.st-key-sidepanel [data-testid="stMarkdownContainer"] li { font-size: 0.85rem; }
[data-testid="stChatMessage"] { min-width: 0; overflow: hidden; }
[data-testid="stMarkdownContainer"] table { display: block; max-width: 100%; overflow-x: auto; font-size: 0.9rem; }
[data-testid="stMarkdownContainer"] th, [data-testid="stMarkdownContainer"] td { white-space: nowrap; }
</style>""", unsafe_allow_html=True)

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
    """Queue a question; it is answered inside the chat column so progress shows in place."""
    st.session_state.pending = question
    st.rerun()


def _steps_label(n: int) -> str:
    return f"Steps: {n} tool call{'s' if n != 1 else ''}"


def answer_pending() -> None:
    """Run the agent with a live status box listing each tool call as it happens."""
    question = st.session_state.pop("pending")
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.status("Working…", expanded=True) as status:
            steps: list[str] = []

            def progress(line: str) -> None:
                # Only our own tool calls are steps; model requests and retries just mean "thinking".
                if not line.startswith("Calling "):
                    status.update(label="Thinking…")
                    return
                call = line.removeprefix("Calling ")
                steps.append(call)
                status.update(label=f"Running {call.split('(')[0]}…")
                status.write(f"`{call}`")

            a = agent.ask(question, progress)
            status.update(label=_steps_label(len(steps)), state="complete", expanded=False)
    st.session_state.messages.append({"role": "assistant", "content": a.text, "calls": a.tool_calls,
                                      "note": a.note, "provider": a.provider, "steps": steps})
    st.rerun()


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

chat_col, side_col = st.columns([7, 3], gap="medium")  # chat gets ~70% of the width

# ---------- chat ----------
with chat_col:
    # Conversation scrolls inside a box sized to the window; the input stays visible below it.
    with st.container(border=True, key="chatbox"):  # sized and made scrollable in the CSS above
        if not st.session_state.messages and not st.session_state.get("pending"):
            st.info("Ask about US airports: rank candidates in a region, compare congestion, long-haul share, "
                    "unmet demand, or how the score works. Follow-up questions keep the context.")
        for m in st.session_state.messages:
            with st.chat_message(m["role"]):
                if m.get("steps"):
                    with st.expander(_steps_label(len(m["steps"]))):
                        for s in m["steps"]:
                            st.markdown(f"`{s}`")
                st.markdown(m["content"])
                if m.get("note"):
                    st.caption(f"⚠ {m['note']}")
        if st.session_state.get("pending"):
            answer_pending()

    # Bring the newest message into view, like a chat app (same-origin script reaches the page).
    # The message count makes the snippet differ per turn, so Streamlit re-runs it each time.
    components.html(f"""<script>
      // turn {len(st.session_state.messages)}
      const go = () => {{
        const box = window.parent.document.querySelector('.st-key-chatbox');
        const msgs = box ? box.querySelectorAll('[data-testid="stChatMessage"]') : [];
        if (msgs.length) box.scrollTop += msgs[msgs.length - 1].getBoundingClientRect().top
                                    - box.getBoundingClientRect().top - 8;
      }};
      [100, 400, 1200].forEach(t => setTimeout(go, t));
    </script>""", height=0)

# ---------- input: outside the columns, so Streamlit pins it to the bottom of the window ----------
# The mic button inside the box records voice; Gemini transcribes it into a question.
sent = st.chat_input("Ask a question or a follow-up…", accept_audio=True)
if sent:
    question = (sent.text or "").strip()
    if not question and sent.audio is not None:
        with st.spinner("Transcribing…"):
            question = transcribe(sent.audio.getvalue()) or ""
    if question:
        ask(question)

# ---------- evidence + leaderboard ----------
with side_col, st.container(key="sidepanel"):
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
                                hub=None if hub == "Any" else hub, weights=weights, top_n=10)
            rows = out["data"] or []
            if rows:
                df = pd.DataFrame(rows)[["hub", "rank_in_this_answer_within_tier", "iata", "name", "score",
                                         "confidence", "pax_12m", "pax_cagr_3y", "load_factor", "avg_taxi_out"]]
                df = df.rename(columns={"rank_in_this_answer_within_tier": "#", "pax_12m": "passengers",
                                        "pax_cagr_3y": "growth/yr",
                                        "load_factor": "load factor", "avg_taxi_out": "taxi-out min"})
                st.dataframe(df, hide_index=True, use_container_width=True, column_config={
                    "growth/yr": st.column_config.NumberColumn(format="percent"),
                    "load factor": st.column_config.NumberColumn(format="percent"),
                    "passengers": st.column_config.NumberColumn(format="compact"),
                    "taxi-out min": st.column_config.NumberColumn(format="%.1f"),
                })
            for cav in out["caveats"]:
                st.caption(cav)
