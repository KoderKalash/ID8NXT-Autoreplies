# Support inbox prototype

Hello Head of Customer Operations,

I built a review-first inbox copilot against the 24 messages and the supplied open-service-ticket export. For every message it produces a consistent category, priority, sentiment, exact ticket match (where an `SR-#####` reference exists), ticket context, a customer-ready draft, and a routing decision. The full output is available as both JSON and CSV, and a small review dashboard makes individual decisions easy to inspect.

The sample demonstrates that simple status questions with an exact current ticket can be identified as candidates for a future controlled auto-reply flow. More importantly, it routes high-risk cases to people: safety concerns, identity documents, refund queries without order/refund data, legal threats, repeated missed visits, and conduct or cash-payment complaints. No emails are sent by this prototype.

I would not take "reply automatically to every email" live by Monday. The supplied ticket export cannot confirm refunds, policies, customer identity, or a technician's real-time location; a confident automated answer in those cases could damage customer trust. I would also avoid sending sensitive documents to a model before data handling and redaction controls are agreed.

Next, I recommend a phased rollout: first have agents approve or edit drafts and capture their corrections; then enable auto-send only for a narrow, monitored set of exact-ticket schedule confirmations; finally expand only after measuring accuracy, reopen/contact rates, escalation quality, and customer satisfaction. Before any live deployment, connect authoritative order, refund, and scheduling sources; define escalation ownership and response SLAs; and complete privacy, access-control, and audit requirements.

Best,

Kalash
