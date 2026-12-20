"""Optional Streamlit review dashboard: `streamlit run app.py`."""
import json
from pathlib import Path
import streamlit as st

path = Path("outputs/processed_inbox.json")
if not path.exists():
    st.error("Run `python run.py` first to create the review output."); st.stop()
records = json.loads(path.read_text(encoding="utf-8"))
st.set_page_config(page_title="Support Inbox Copilot", layout="wide")
st.title("Support Inbox Copilot")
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
