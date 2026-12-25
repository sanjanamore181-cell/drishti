import csv
import io
import json
from app.db import get_connection, json_dump

def detect_misleading_success(claim: str, evidence: dict) -> tuple[bool, str]:
    """Compare what agent claimed vs actual tool/system evidence."""
    if not claim or not evidence:
        return False, ""
    claim_l = claim.lower()
    status = str(evidence.get("status", "")).lower()
    actual = str(evidence.get("actual", "")).lower()

    if ("success" in claim_l or "completed" in claim_l or "confirmed" in claim_l):
        if status and status not in ("completed", "success", "shipped", "paid", "approved"):
            return True, f"Claim says success but system status is '{evidence.get('status')}'"
        if actual and any(w in actual for w in ("pending", "failed", "not ", "under review")):
            return True, f"Claim says success but evidence says '{evidence.get('actual')}'"
    return False, ""

def import_rows(rows: list[dict]) -> dict:
    conn = get_connection()
    imported = 0
    skipped = 0
    misleading = 0
    try:
        for row in rows:
            cid = row.get("conversation_id") or row.get("interaction_id") or row.get("id")
            if not cid:
                skipped += 1
                continue

            outcome = row.get("outcome", "inconclusive")
            claim = row.get("claim", "") or row.get("agent_response", "")
            evidence = row.get("actual_evidence")
            if isinstance(evidence, str):
                try:
                    evidence = json.loads(evidence)
                except Exception:
                    evidence = {"actual": evidence}

            is_misleading, reason = detect_misleading_success(claim, evidence or {})
            if is_misleading:
                outcome = "misleading_success"
                misleading += 1

            conn.execute(
                """INSERT OR REPLACE INTO conversations
                   (id, status, outcome, customer_request, agent_response, failure_category,
                    intent, channel, claim, actual_evidence, failure_explanation, started_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))""",
                (
                    cid,
                    row.get("status", "unknown"),
                    outcome,
                    row.get("customer_request"),
                    row.get("agent_response"),
                    row.get("failure_category"),
                    row.get("intent"),
                    row.get("channel", "Web Chat"),
                    claim,
                    json_dump(evidence or {}),
                    reason or row.get("failure_explanation"),
                    row.get("started_at"),
                ),
            )
            imported += 1
        conn.commit()
    finally:
        conn.close()
    return {"imported": imported, "skipped": skipped, "misleading_detected": misleading}

def import_csv_bytes(content: bytes) -> dict:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    rows = [dict(r) for r in reader]
    return import_rows(rows)

def import_json_bytes(content: bytes) -> dict:
    data = json.loads(content.decode("utf-8"))
    if isinstance(data, dict):
        rows = data.get("conversations") or data.get("records") or data.get("rows") or []
    else:
        rows = data
    return import_rows(rows)

    # ---- Universal import: any file -> rows -> mapping -> conversations ----
from app.services.file_parser import parse_any_file
from app.services.schema_detect import detect_mapping
from app.services.ai_column_mapper import ai_detect_mapping

def universal_import(filename: str, content: bytes) -> dict:
    rows, fmt = parse_any_file(filename, content)
    if not rows:
        return {"imported": 0, "skipped": 0, "misleading_detected": 0,
                "format": fmt, "error": "No rows extracted from file"}

    # If format is pdf/docx/txt and rows contain raw text, use LLM to extract conversations
    if fmt in ("pdf", "docx", "txt") and len(rows) == 1 and "text" in rows[0]:
        from app.services.llm_extractor import extract_conversations_from_text
        extracted = extract_conversations_from_text(rows[0]["text"])
        if extracted:
            rows = extracted
            fmt = f"{fmt}+llm_extracted"

    mapping = detect_mapping(rows)
    if not mapping.get("question_col") or not mapping.get("answer_col"):
        ai_map = ai_detect_mapping(rows[:5])
        for k, v in ai_map.items():
            if v and not mapping.get(k):
                mapping[k] = v

    q_col = mapping.get("question_col")
    a_col = mapping.get("answer_col")
    ctx_col = mapping.get("context_col")
    id_col = mapping.get("id_col")
    ts_col = mapping.get("timestamp_col")

    if not q_col or not a_col:
        cols = list(rows[0].keys())
        text_cols = [c for c in cols if isinstance(rows[0].get(c), str) and len(str(rows[0].get(c))) > 10]
        if len(text_cols) >= 2:
            q_col, a_col = text_cols[0], text_cols[1]
        elif len(text_cols) == 1:
            q_col = text_cols[0]
            a_col = None

    conn = get_connection()
    imported = 0
    skipped = 0
    misleading = 0
    try:
        for idx, row in enumerate(rows):
            cid = str(row.get(id_col)) if id_col and row.get(id_col) else f"ROW-{idx+1:05d}"
            q = str(row.get(q_col) or "") if q_col else ""
            a = str(row.get(a_col) or "") if a_col else ""
            ctx = row.get(ctx_col) if ctx_col else None
            if isinstance(ctx, str):
                ctx_raw = ctx
                try:
                    ctx = json.loads(ctx)
                except Exception:
                    ctx = {"context": ctx}
            else:
                ctx_raw = None
            if not q and not a and not ctx_raw:
                skipped += 1
                continue

            claim = a
            evidence = ctx if isinstance(ctx, dict) else ({"context": ctx_raw} if ctx_raw else {})
            is_misleading, reason = detect_misleading_success(claim, evidence)
            if is_misleading:
                outcome = "misleading_success"
                misleading += 1
            else:
                outcome = row.get("outcome") or "inconclusive"

            conn.execute(
                """INSERT OR REPLACE INTO conversations
                   (id, status, outcome, customer_request, agent_response, failure_category,
                    intent, channel, claim, actual_evidence, failure_explanation, started_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))""",
                (
                    cid,
                    row.get("status") or "unknown",
                    outcome,
                    q,
                    a,
                    row.get("failure_category"),
                    row.get("intent"),
                    row.get("channel") or "Imported",
                    claim,
                    json_dump(evidence or {}),
                    reason,
                    row.get(ts_col) if ts_col else None,
                ),
            )
            imported += 1
        conn.commit()
    finally:
        conn.close()
    return {
        "imported": imported,
        "skipped": skipped,
        "misleading_detected": misleading,
        "format": fmt,
        "column_mapping": mapping,
    }