# Support Inbox Copilot

A local, review-first prototype for Kelvin Home Appliances' support inbox. It processes every one of the 24 supplied synthetic emails, joins only on an exact service-ticket ID, drafts a grounded response, and routes unsafe or uncertain cases to a person. It never sends email.

## Why review first

The request was for automatic replies to every message. The supplied service-ticket export does not prove refund eligibility, policy, customer identity, real-time technician location, or any order facts. Automatically replying beyond the verified ticket data would risk unsupported promises. The prototype therefore treats `AUTO_REPLY_ELIGIBLE` as a future controlled-rollout signal, not an instruction to send.

## Run

Requires Python 3.11+ (the project itself uses only the standard library).

```powershell
python run.py
```

This writes `outputs/processed_inbox.json` and `outputs/processed_inbox.csv`. Both contain one record per input email. The synthetic data is included under `data/` because the client explicitly described it as invented.

For the optional review interface:

```powershell
pip install -r requirements.txt
streamlit run app.py
```

## Share a live demo

This app is ready for Streamlit Community Cloud: it loads the included synthetic sample directly, so it does not depend on local output files or secrets. After pushing the latest commit to GitHub, create an app in Streamlit Community Cloud and select:

- Repository: `KoderKalash/ID8NXT-Autoreplies`
- Branch: `main`
- Main file path: `app.py`

The deployment page will provide a public `streamlit.app` URL to share. Do not add any secrets for this demo.

## Test

```powershell
python -m unittest discover -s tests -v
```

The standard-library suite covers safety escalation, unsupported refund promises, unmatched-ticket grounding, all-24-message completeness/export, and malformed input. `pytest` is included as an optional familiar runner.

## Design

```
JSON inbox + ticket export → exact ID matching → deterministic classification
                         → safety/routing rules → grounded draft → JSON/CSV/dashboard
```

The pipeline is intentionally deterministic and API-free, so it remains usable when an AI service is unavailable and each decision is auditable. Exact `SR-#####` IDs are matched to the export; partial IDs, order references, and absent tickets remain unmatched. Every result records the match rationale and processing mode.

## Safety mechanisms

- No email delivery integration exists.
- Hard rules escalate safety reports, sensitive identity information, refund disputes without proof, legal threats, serious complaints, cash-payment/conduct reports, repeated contacts, and ambiguous matches.
- Responses only state supplied ticket status, date, slot, and product. They do not make refund, repair, or policy promises.
- The included sample preserves the supplied fabricated data. In a live deployment, redact/minimize inputs and use approved retention and access controls before model processing.

## Limits and next steps

Rules are English-led and intentionally simple; Hindi/mixed-language status messages can be matched by ticket but are not deeply interpreted. The export is a dated snapshot, so appointment data must be refreshed from an authoritative source before sending. There is no customer identity verification, threaded-conversation grouping, attachment handling, or real-time technician tracking.

At 1,800 emails/week, run this as an idempotent queue keyed by provider message ID, with retries/dead-letter handling, audit logs, monitoring for routing and agent edits, and a human-review work queue. If adding an LLM, batch low-risk classifications, cache ticket retrieval, enforce rate limits, and measure usage from actual prompts and chosen model pricing; cost cannot be estimated responsibly without those inputs. Start with agent-approved drafts, then tightly scoped exact-ticket status auto-replies with rollback and quality thresholds.

## Project layout

- `support_inbox/pipeline.py` — ingestion-tolerant processing, matching, safety, and export
- `run.py` — one-command batch runner
- `app.py` — optional Streamlit review UI
- `tests/` — pipeline and safety checks
- `CLIENT_NOTE.md` — client-facing implementation note

## Development and AI Assistance

This project was directed by Kalash Sharma with assistance from OpenAI Codex. The problem framing, review-first approach, safety priorities, and implementation direction were human-directed. Codex assisted with scaffolding and implementation during an iterative development process. The generated code and outputs were executed and checked in this working session; further human review is required before any production use.
