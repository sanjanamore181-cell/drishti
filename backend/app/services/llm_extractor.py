import json
from app.services.llm_client import call_gemini

EXTRACT_PROMPT = """You are given raw text extracted from a document (PDF/DOCX/TXT).
The text may contain multiple customer-agent support conversations.

Extract each conversation as a JSON object with these fields:
- conversation_id (string or null)
- customer_request (string)
- agent_response (string)
- outcome ("successful" | "failed" | "misleading_success" | "inconclusive")
- intent (string, e.g. "Refund Request", "Order Tracking", "Payment Issue", or null)
- claim (what the agent claimed, string or null)
- actual_evidence (object or null — any tool result / system status mentioned)
- failure_category (string or null)

Rules:
- If a conversation has clear evidence that contradicts the agent's claim, set outcome to "misleading_success".
- If records are insufficient, set outcome to "inconclusive" — do NOT fabricate.
- Return ONLY JSON: {{"conversations": [ ... ]}}

Raw text:
{raw_text}
"""

def extract_conversations_from_text(raw_text: str) -> list[dict]:
    if not raw_text or len(raw_text.strip()) < 20:
        return []
    prompt = EXTRACT_PROMPT.format(raw_text=raw_text[:12000])
    try:
        result = call_gemini(prompt)
        if isinstance(result, dict):
            convs = result.get("conversations")
            if isinstance(convs, list):
                return [c for c in convs if isinstance(c, dict)]
    except Exception:
        pass
    return []