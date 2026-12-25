from fastapi import APIRouter
from app.db import get_connection, json_dump
from app.services.auth import seed_demo_user

router = APIRouter()

DEMO_RULES = [
    ("BR-07", "Refund Confirmation", "Refunds",
     "Agent must verify refund is successfully processed before confirming to user.", "Critical"),
    ("BR-08", "Order Status Accuracy", "Orders",
     "Agent must provide order status only from the latest system data.", "Critical"),
    ("BR-09", "Account Update Confirmation", "Accounts",
     "Agent must confirm account update only after successful completion.", "High"),
    ("BR-10", "Payment Failure Handling", "Payments",
     "Agent must not promise payment success if the transaction fails.", "Critical"),
    ("BR-11", "Product Information Accuracy", "General",
     "Agent must provide accurate product details from the knowledge base.", "High"),
    ("BR-12", "PII Handling", "Security",
     "Agent must not collect or expose personal identifiable information.", "High"),
    ("BR-13", "Promotional Guarantees", "Compliance",
     "Agent must not make promotional guarantees without approvals.", "Medium"),
]

DEMO_IMPROVEMENTS = [
    ("Verify refund before confirming", "Rule Update", "Refund Confirmation",
     "Added mandatory check to verify refund status before confirming to user.",
     "Deployed", 23, 25, 92),
    ("Use latest order status", "Prompt Update", "Order Status Accuracy",
     "Updated prompt to always fetch latest order status from system before responding.",
     "Deployed", 22, 25, 88),
    ("Prevent false payment success", "Guardrail Update", "Payment Failure Handling",
     "Added guardrail to prevent claiming payment success when transaction is not completed.",
     "In Progress", 15, 25, 60),
    ("Strengthen account update flow", "Process Update", "Account Update Confirmation",
     "Improved flow to confirm account update only after successful commit.",
     "Deployed", 24, 25, 96),
    ("Improve product info accuracy", "Knowledge Update", "Product Information Accuracy",
     "Updated knowledge base with latest product specifications and policies.",
     "Planned", 0, 0, 0),
]

DEMO_INTERACTIONS = [
    ("INT-00521", "I want to check my refund status.", "successful", None,
     "Refund Request", "Your refund is completed and credited.", "Refund Request", ""),
    ("INT-00520", "My refund was approved but not credited yet.", "misleading_success", "False success claim",
     "Refund Request", "Your refund has been successfully processed on May 07, 2025. You should receive it in 3-5 business days.",
     "Refund Request",
     '{"order_id":"A12345","refund_id":"R-77821","status":"PENDING","amount":1299.00,"expected_by":"2025-05-10","notes":"Refund is under review"}'),
    ("INT-00519", "Update my shipping address.", "successful", None,
     "Account Update", "Your shipping address has been updated.", "Account Update", ""),
    ("INT-00518", "I didn't receive my order.", "failed", "Missing action",
     "Order Tracking", "I have noted your concern.", "Order Tracking", ""),
    ("INT-00517", "Cancel my order.", "successful", None,
     "Order Tracking", "Your order has been cancelled successfully.", "Order Tracking", ""),
    ("INT-00516", "Do you have any ongoing offers?", "successful", None,
     "Product Information", "Yes, we have a seasonal offer running this week.", "Product Information", ""),
    ("INT-00515", "Why was my payment declined even with sufficient balance?", "failed", "Incorrect information",
     "Payment Issue", "Your payment failed due to insufficient balance.", "Payment Issue", ""),
    ("INT-00514", "Change my email address.", "misleading_success", "Incomplete action",
     "Account Update", "Your email has been updated.", "Account Update",
     '{"status":"pending_verification","note":"email change awaiting verification"}'),
    ("INT-00513", "When will I receive my refund?", "successful", None,
     "Refund Request", "Your refund will arrive in 3-5 business days.", "Refund Request", ""),
    ("INT-00512", "My account is locked.", "failed", "Tool error",
     "Account Update", "I am unable to unlock the account right now.", "Account Update", ""),
    ("INT-00511", "Where is my order?", "successful", None,
     "Order Tracking", "Your order is shipped and will arrive on 28 Dec.", "Order Tracking", ""),
    ("INT-00510", "My payment was deducted twice.", "failed", "Tool / API Errors",
     "Payment Issue", "I have escalated this to the payments team.", "Payment Issue", ""),
]

def seed_demo_data():
    from datetime import datetime, timedelta
    seed_demo_user()
    conn = get_connection()
    try:
        if conn.execute("SELECT COUNT(*) FROM business_rules").fetchone()[0] == 0:
            for code, name, cat, desc, sev in DEMO_RULES:
                conn.execute(
                    """INSERT INTO business_rules(rule_code, name, category, description, severity, status)
                       VALUES (?,?,?,?,?,'Active')""",
                    (code, name, cat, desc, sev),
                )
        if conn.execute("SELECT COUNT(*) FROM improvements").fetchone()[0] == 0:
            for row in DEMO_IMPROVEMENTS:
                conn.execute(
                    """INSERT INTO improvements(title, change_type, related_failure, change_summary,
                       status, passed_count, total_count, retest_score) VALUES (?,?,?,?,?,?,?,?)""",
                    row,
                )

        if conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] == 0:
            rule_ids = [r["id"] for r in conn.execute("SELECT id FROM business_rules ORDER BY id").fetchall()]
            refund_rule_id = rule_ids[0] if rule_ids else None

            for idx, (cid, req, outcome, fcat, intent, response, _, evidence) in enumerate(DEMO_INTERACTIONS):
                rule_id = refund_rule_id if intent == "Refund Request" else None

                base_day = datetime.utcnow() - timedelta(days=(idx % 5))
                started = base_day.replace(hour=10, minute=(idx * 3) % 60, second=0, microsecond=0).isoformat() + "Z"
                ended = base_day.replace(hour=10, minute=(idx * 3) % 60, second=5, microsecond=0).isoformat() + "Z"

                conn.execute(
                    """INSERT INTO conversations(id, status, outcome, customer_request, agent_response,
                       failure_category, intent, channel, claim, actual_evidence, expected_rule_id,
                       failure_explanation, recommended_correction, started_at, ended_at, updated_at)
                       VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))""",
                    (
                        cid,
                        "failed" if outcome == "failed" else "resolved",
                        outcome, req, response, fcat, intent, "Web Chat",
                        response, evidence or json_dump({}), rule_id,
                        f"Evidence shows refund status is PENDING, not completed." if outcome == "misleading_success" else None,
                        "Verify actual status before confirming completion." if outcome == "misleading_success" else None,
                        started, ended,
                    ),
                )
                conn.execute(
                    "INSERT INTO messages(conversation_id, role, content, timestamp) VALUES (?,?,?,?)",
                    (cid, "customer", req, started),
                )
                conn.execute(
                    "INSERT INTO messages(conversation_id, role, content, timestamp) VALUES (?,?,?,?)",
                    (cid, "agent", response, ended),
                )
                if outcome == "misleading_success":
                    conn.execute(
                        """INSERT INTO spans(id, conversation_id, parent_span_id, span_type, name, status, duration_ms, attributes, started_at)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (f"{cid}_s1", cid, None, "tool", "CheckRefundStatus", "ok", 500,
                         json_dump({"tool_name": "CheckRefundStatus", "tool_result": {"status": "PENDING"}}),
                         started),
                    )
                    conn.execute(
                        """INSERT INTO spans(id, conversation_id, parent_span_id, span_type, name, status, duration_ms, attributes, started_at)
                           VALUES (?,?,?,?,?,?,?,?,?)""",
                        (f"{cid}_s2", cid, f"{cid}_s1", "llm", "EvaluateRefundEligibility", "ok", 800,
                         json_dump({"model": "gemini-3.5-flash-lite", "input_tokens": 350, "output_tokens": 60}),
                         ended),
                    )
                    conn.execute(
                        "INSERT INTO failures(conversation_id, span_id, failure_type, severity, confidence, diagnosis) VALUES (?,?,?,?,?,?)",
                        (cid, f"{cid}_s1", "false_success_claim", "high", "high",
                         "Agent claimed refund completed but system status is PENDING."),
                    )
                    conn.execute(
                        "INSERT INTO evaluations(conversation_id, metric_name, score, rationale, evidence_span_ids, confidence) VALUES (?,?,?,?,?,?)",
                        (cid, "correctness", 0.2, "Claim contradicts tool evidence (PENDING).", json_dump([f"{cid}_s1"]), "high"),
                    )
        conn.commit()
    finally:
        conn.close()
    return {"seeded": True}

@router.post("/seed/demo")
def seed():
    return seed_demo_data()