"""Streamlit review dashboard: `streamlit run app.py`."""
import json
from pathlib import Path
import streamlit as st
from support_inbox.pipeline import process

st.set_page_config(page_title="Support Inbox Copilot", layout="wide")


@st.cache_data
def load_records():
    """Build the demo data at startup so a fresh hosted app needs no artifacts."""
    payload = json.loads(Path("data/client-inbox.json").read_text(encoding="utf-8"))
    return process(payload)


records = load_records()
st.title("Support Inbox Copilot")
st.caption("Demonstration only — it generates drafts and routing decisions; it never sends email.")
counts = {d: sum(r["routing_decision"] == d for r in records) for d in ("DRAFT_FOR_REVIEW", "ESCALATE_TO_HUMAN", "AUTO_REPLY_ELIGIBLE")}
cols = st.columns(4)
cols[0].metric("Processed", len(records)); cols[1].metric("Review drafts", counts["DRAFT_FOR_REVIEW"]); cols[2].metric("Escalated", counts["ESCALATE_TO_HUMAN"]); cols[3].metric("Auto-reply eligible", counts["AUTO_REPLY_ELIGIBLE"])
decision = st.multiselect("Routing decision", list(counts), default=list(counts))
filtered = [r for r in records if r["routing_decision"] in decision]
st.dataframe([{k: r[k] for k in ("email_id", "subject", "category", "priority", "sentiment", "matched_ticket_id", "routing_decision")} for r in filtered], use_container_width=True)
selected = st.selectbox("Inspect email", [r["email_id"] for r in filtered])
record = next(r for r in records if r["email_id"] == selected)
st.subheader(record["subject"]); st.write(record["original_message"]); st.json({k: record[k] for k in ("category", "intent", "priority", "sentiment", "matched_ticket_id", "relevant_ticket_context", "routing_decision", "escalation_reason")})
st.subheader("Suggested response"); st.write(record["suggested_response"])
