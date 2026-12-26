"""Streamlit front end for the Sponsorship & Partnership Scout (unofficial prototype)."""
import os

import pandas as pd
import streamlit as st

from scout.agent import DEFAULT_MODEL, GeminiLLM, run_agent
from scout.tools import ToolBox

QUEUE_PATH = os.environ.get("QUEUE_PATH", "approval_queue.csv")
MAX_RUNS_PER_SESSION = 5

st.set_page_config(page_title="Sponsorship & Partnership Scout (unofficial prototype)", page_icon="🧭", layout="wide")
st.title("Sponsorship & Partnership Scout")
st.warning("**Unofficial prototype** built from public information by an applicant. It is not affiliated with Global Games. "
           "It uses no personal data about participants, never sends email, and every draft needs a person's approval.")

try:
    api_key = st.secrets["GEMINI_API_KEY"]
except Exception:
    api_key = os.environ.get("GEMINI_API_KEY", "")

st.session_state.setdefault("runs", 0)

with st.sidebar:
    st.header("How it works")
    st.markdown("1. You enter a public website.\n2. The AI **chooses** which tool to use next: fetch the page, score the fit with a fixed rubric, then log a recommendation.\n"
                "3. Anything it drafts waits for **human review**.\n\nWebsite text is treated as untrusted. Phone numbers and emails are removed before the model sees them.")
    st.caption(f"Model: {DEFAULT_MODEL} (free tier). Runs this session: {st.session_state['runs']} of {MAX_RUNS_PER_SESSION}")

with st.form("scout"):
    url = st.text_input("Organisation website (public pages only)", placeholder="https://example.co.nz")
    name = st.text_input("Organisation name (optional)")
    go = st.form_submit_button("Run the agent")

if go:
    if not url.strip():
        st.error("Please enter a website address.")
    elif not api_key:
        st.error("No GEMINI_API_KEY is set. Add it in the app's secrets or environment to run the agent.")
    elif st.session_state["runs"] >= MAX_RUNS_PER_SESSION:
        st.error("Run limit reached for this session. Please refresh to start again.")
    else:
        st.session_state["runs"] += 1
        with st.spinner("The agent is researching..."):
            try:
                result = run_agent(url.strip(), GeminiLLM(api_key), ToolBox(queue_path=QUEUE_PATH), company_name=name.strip())
            except Exception as exc:
                st.error(f"The run failed: {exc}. The free tier can hit rate limits. Please try again in a minute.")
            else:
                st.subheader("Result")
                st.write(result.summary or "No summary returned.")
                if result.score is not None:
                    st.metric("Fit score (rubric out of 100)", result.score)
                st.caption("Logged for human review." if result.logged else "Nothing was logged for this run.")
                with st.expander("What the agent did, step by step"):
                    for i, step in enumerate(result.trace, 1):
                        if step.kind == "tool_call":
                            st.markdown(f"**{i}. Agent chose tool:** `{step.name}`")
                            st.json(step.data)
                        elif step.kind == "tool_result":
                            shown = dict(step.data)
                            if "text" in shown:
                                shown["text"] = str(shown["text"])[:500] + " ..."
                            st.markdown(f"**{i}. Tool returned:**")
                            st.json(shown)
                        else:
                            st.markdown(f"**{i}. {step.kind}:** {step.data}")

st.divider()
st.subheader("Human review queue")
if os.path.exists(QUEUE_PATH):
    df = pd.read_csv(QUEUE_PATH, dtype=str).fillna("")
    st.dataframe(df[["timestamp_utc", "company_name", "recommendation", "score", "status"]], use_container_width=True)
    pending = df.index[df["status"] == "PENDING_HUMAN_REVIEW"].tolist()
    if pending:
        idx = st.selectbox("Review a pending item", pending, format_func=lambda i: f"{df.loc[i, 'company_name']} ({df.loc[i, 'recommendation']})")
        st.text_input("Subject", df.loc[idx, "email_subject"], key=f"s{idx}")
        st.text_area("Draft (edit before any use)", df.loc[idx, "email_body"], height=220, key=f"b{idx}")
        c1, c2 = st.columns(2)
        if c1.button("Mark approved"):
            df.loc[idx, "status"] = "APPROVED_BY_HUMAN"
            df.to_csv(QUEUE_PATH, index=False)
            st.success("Marked approved. This app still does not send anything.")
        if c2.button("Mark rejected"):
            df.loc[idx, "status"] = "REJECTED_BY_HUMAN"
            df.to_csv(QUEUE_PATH, index=False)
            st.info("Marked rejected.")
else:
    st.info("The queue is empty. Run the agent to add an item.")
