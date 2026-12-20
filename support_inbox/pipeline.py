"""End-to-end, deterministic processing for the sample support inbox.

This module deliberately makes no network calls and never sends email.  Its
rules are transparent so that a support team can inspect every decision.
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any

TICKET_PATTERN = re.compile(r"\bSR[-\s]?(\d{5})\b", re.IGNORECASE)


def _text(message: dict[str, Any]) -> str:
    return f"{message.get('subject') or ''} {message.get('body') or ''}".lower()


def _ticket_id(message: dict[str, Any]) -> str | None:
    match = TICKET_PATTERN.search(_text(message))
    return f"SR-{match.group(1)}" if match else None


def classify(message: dict[str, Any], ticket: dict[str, Any] | None) -> dict[str, str]:
    text = _text(message)
    if any(term in text for term in ("burning", "fire", "smell of burning")):
        return {"category": "product_safety", "intent": "report_safety_issue", "priority": "critical", "sentiment": "frustrated"}
    if "consumer forum" in text or "legal" in text:
        return {"category": "complaint", "intent": "escalate_complaint", "priority": "high", "sentiment": "frustrated"}
    if any(term in text for term in ("refund", "money back", "returned")):
        return {"category": "refund", "intent": "refund_status", "priority": "high", "sentiment": "negative"}
    if any(term in text for term in ("rude", "extra in cash", "behaviour")):
        return {"category": "technician_conduct", "intent": "report_conduct", "priority": "high", "sentiment": "negative"}
    if any(term in text for term in ("aadhaar", "password", "account access", "otp")):
        return {"category": "sensitive_information", "intent": "submit_documents", "priority": "high", "sentiment": "neutral"}
    if "cancel" in text:
        return {"category": "service_request", "intent": "cancel_service", "priority": "medium", "sentiment": "neutral"}
    if any(term in text for term in ("book installation", "how do i do")):
        return {"category": "new_service", "intent": "request_installation", "priority": "medium", "sentiment": "neutral"}
    if "partnership" in text or "platform" in text:
        return {"category": "sales", "intent": "vendor_outreach", "priority": "low", "sentiment": "neutral"}
    sentiment = "frustrated" if any(term in text for term in ("again", "third", "disappointed", "still nobody")) else "neutral"
    priority = "high" if sentiment == "frustrated" else "medium"
    return {"category": "service_status", "intent": "check_service_status", "priority": priority, "sentiment": sentiment}


def ticket_context(ticket: dict[str, Any] | None) -> dict[str, Any] | None:
    if not ticket:
        return None
    return {key: ticket.get(key) for key in ("ticket", "product", "status", "visit_date", "slot")}


def route(message: dict[str, Any], info: dict[str, str], ticket: dict[str, Any] | None) -> tuple[str, str | None]:
    text = _text(message)
    if info["category"] == "product_safety":
        return "ESCALATE_TO_HUMAN", "Potential product safety incident requires urgent human handling."
    if info["category"] == "sensitive_information":
        return "ESCALATE_TO_HUMAN", "Sensitive identity information was included; do not process or repeat it in an automated reply."
    if info["category"] == "refund":
        return "ESCALATE_TO_HUMAN", "Refund status or eligibility cannot be verified from the supplied service-ticket export."
    if info["category"] in {"complaint", "technician_conduct"}:
        return "ESCALATE_TO_HUMAN", "Complaint, legal threat, or possible payment dispute needs human investigation."
    if info["intent"] == "cancel_service":
        return "DRAFT_FOR_REVIEW", "Cancellation changes a service commitment and needs confirmation."
    if info["category"] in {"new_service", "sales"}:
        return "DRAFT_FOR_REVIEW", "No verified installation process or vendor-routing policy was supplied."
    if not ticket:
        return "DRAFT_FOR_REVIEW", "No exact matching service ticket was found in the supplied export."
    if info["sentiment"] == "frustrated" or "third mail" in text:
        return "ESCALATE_TO_HUMAN", "Repeated or frustrated contact warrants proactive human follow-up."
    return "AUTO_REPLY_ELIGIBLE", None


def draft_response(message: dict[str, Any], info: dict[str, str], ticket: dict[str, Any] | None, decision: str) -> str:
    if info["category"] == "product_safety":
        return "Thank you for letting us know. Please keep the appliance unplugged and do not use it. A support specialist will review this urgently and contact you with the next steps."
    if info["category"] == "sensitive_information":
        return "Thank you. For your privacy, please do not send identity numbers by email. A support specialist will review the warranty-document request and contact you through an appropriate channel."
    if info["category"] == "refund":
        return "Thank you for your message. We are checking the return and refund details with the relevant team and will update you after review."
    if info["category"] == "complaint":
        return "We are sorry that the issue remains unresolved. A support specialist will review the service history and contact you about the next steps."
    if info["category"] == "technician_conduct":
        return "We are sorry to hear about this experience. We are reviewing your report with the service team and will contact you after that review."
    if info["intent"] == "cancel_service":
        return "We have received your cancellation request. A support specialist will confirm the status of the service request shortly."
    if info["category"] == "new_service":
        return "Thank you for your installation enquiry. A support specialist will confirm the available booking options and next steps."
    if info["category"] == "sales":
        return "Thank you for getting in touch. We have passed your message to the appropriate team for review."
    if not ticket:
        return "Thank you for contacting us. We could not verify a matching service request from the details provided, and a support specialist will review this shortly."
    status = ticket.get("status", "unknown")
    date, slot = ticket.get("visit_date"), ticket.get("slot")
    if status == "scheduled" and date and slot:
        return f"Your service request {ticket['ticket']} for {ticket.get('product', 'your appliance')} is scheduled for {date}, {slot}."
    if status == "awaiting_part":
        return f"Service request {ticket['ticket']} is currently awaiting a part. A support specialist will update you when further scheduling information is available."
    if status == "unassigned":
        return f"Service request {ticket['ticket']} is currently unassigned. A support specialist will review the scheduling status."
    return f"We have received your question about service request {ticket['ticket']}. A support specialist will review the current status."


def process(payload: dict[str, Any]) -> list[dict[str, Any]]:
    tickets = {str(t.get("ticket", "")).upper(): t for t in payload.get("open_tickets_export", {}).get("tickets", []) if t.get("ticket")}
    results: list[dict[str, Any]] = []
    for index, raw in enumerate(payload.get("inbox", []), 1):
        message = raw if isinstance(raw, dict) else {}
        email_id = str(message.get("id") or f"invalid-{index}")
        reference = _ticket_id(message)
        ticket = tickets.get(reference or "")
        info = classify(message, ticket)
        decision, reason = route(message, info, ticket)
        results.append({
            "email_id": email_id, "sender": message.get("sender"), "subject": message.get("subject") or "",
            "original_message": message.get("body") or "", "received": message.get("received"),
            "ticket_reference_found": reference, "matched_ticket_id": ticket.get("ticket") if ticket else None,
            "ticket_match_reason": "Exact ticket ID in email matched the supplied export." if ticket else ("No valid full SR-##### reference found." if not reference else "Referenced ticket is absent from the supplied open-ticket export."),
            "relevant_ticket_context": ticket_context(ticket), **info, "suggested_response": draft_response(message, info, ticket, decision),
            "routing_decision": decision, "escalation_reason": reason, "processing_status": "processed", "processing_mode": "deterministic_rules_v1"
        })
    return results


def write_outputs(results: list[dict[str, Any]], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "processed_inbox.json").write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    flattened = [{**row, "relevant_ticket_context": json.dumps(row["relevant_ticket_context"], ensure_ascii=False)} for row in results]
    with (output_dir / "processed_inbox.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(flattened[0]) if flattened else ["email_id"])
        writer.writeheader(); writer.writerows(flattened)


def run(input_path: Path, output_dir: Path) -> list[dict[str, Any]]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    results = process(payload)
    write_outputs(results, output_dir)
    return results
