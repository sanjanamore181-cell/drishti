from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from datetime import datetime
from app.db import get_connection, json_load
from app.services.ai_analyzer import analyze_and_store
from fastapi.responses import JSONResponse

router = APIRouter()

@router.get("/interactions")
def list_interactions(
    q: Optional[str] = None,
    outcome: Optional[str] = None,
    failure_category: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = 0,
):
    conn = get_connection()
    sql = "SELECT * FROM conversations WHERE 1=1"
    params: list = []
    if q:
        sql += " AND (id LIKE ? OR customer_request LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if outcome and outcome.lower() != "all":
        sql += " AND outcome=?"
        params.append(outcome)
    if failure_category and failure_category.lower() != "all":
        sql += " AND failure_category=?"
        params.append(failure_category)
    total = conn.execute(
        sql.replace("SELECT *", "SELECT COUNT(*)"), params
    ).fetchone()[0]
    sql += " ORDER BY started_at DESC LIMIT ? OFFSET ?"
    params += [limit, offset]
    rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
    conn.close()
    return {"items": rows, "total": total}

@router.get("/interactions/{conv_id}")
def investigate(conv_id: str):
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id=?", (conv_id,)).fetchone()
    if not conv:
        conn.close()
        raise HTTPException(status_code=404, detail="Interaction not found")
    messages = [dict(r) for r in conn.execute(
        "SELECT * FROM messages WHERE conversation_id=? ORDER BY timestamp", (conv_id,)
    ).fetchall()]
    spans = [dict(r) | {"attributes": json_load(r["attributes"], {})}
             for r in conn.execute(
                 "SELECT * FROM spans WHERE conversation_id=? ORDER BY started_at", (conv_id,)
             ).fetchall()]
    failures = [dict(r) for r in conn.execute(
        "SELECT * FROM failures WHERE conversation_id=?", (conv_id,)
    ).fetchall()]
    evals = [dict(r) | {"evidence_span_ids": json_load(r["evidence_span_ids"], [])}
             for r in conn.execute(
                 "SELECT * FROM evaluations WHERE conversation_id=?", (conv_id,)
             ).fetchall()]
    rule = None
    rule_id = conv["expected_rule_id"]
    if rule_id:
        rule_row = conn.execute("SELECT * FROM business_rules WHERE id=?", (rule_id,)).fetchone()
        rule = dict(rule_row) if rule_row else None
    conn.close()
    return {
        "conversation": dict(conv) | {"actual_evidence": json_load(conv["actual_evidence"], {})},
        "messages": messages,
        "spans": spans,
        "failures": failures,
        "evaluations": evals,
        "business_rule": rule,
    }

@router.get("/reliability")
def reliability(days: Optional[int] = None):
    conn = get_connection()
    date_filter = ""
    if days and days > 0:
        date_filter = f" AND started_at >= datetime('now', '-{int(days)} days')"

    total = conn.execute(f"SELECT COUNT(*) FROM conversations WHERE 1=1{date_filter}").fetchone()[0] or 0
    by_outcome = {r["outcome"]: r["c"] for r in conn.execute(
        f"SELECT outcome, COUNT(*) c FROM conversations WHERE 1=1{date_filter} GROUP BY outcome"
    ).fetchall()}
    by_category = [
        {"category": r["failure_category"] or "Unknown", "count": r["c"]}
        for r in conn.execute(
            f"SELECT failure_category, COUNT(*) c FROM conversations "
            f"WHERE failure_category IS NOT NULL AND failure_category != ''{date_filter} "
            f"GROUP BY failure_category ORDER BY c DESC"
        ).fetchall()
    ]
    by_intent = []
    for r in conn.execute(
        f"SELECT intent, outcome, COUNT(*) c FROM conversations WHERE 1=1{date_filter} GROUP BY intent, outcome"
    ).fetchall():
        by_intent.append({"intent": r["intent"] or "Unknown", "outcome": r["outcome"], "count": r["c"]})

    trend_rows = conn.execute(
        f"""SELECT substr(started_at, 1, 10) AS day,
                  SUM(CASE WHEN outcome='successful' THEN 1 ELSE 0 END) AS successful,
                  SUM(CASE WHEN outcome='failed' THEN 1 ELSE 0 END) AS failed,
                  SUM(CASE WHEN outcome='misleading_success' THEN 1 ELSE 0 END) AS misleading,
                  COUNT(*) AS total
           FROM conversations
           WHERE started_at IS NOT NULL{date_filter}
           GROUP BY day
           ORDER BY day"""
    ).fetchall()
    trend = []
    for r in trend_rows:
        day_total = r["total"] or 0
        rate = round((r["successful"] / day_total) * 100, 1) if day_total else 0.0
        trend.append({
            "day": r["day"],
            "successful": r["successful"],
            "failed": r["failed"],
            "misleading": r["misleading"],
            "total": day_total,
            "success_rate": rate,
        })

    conn.close()

    def pct(x):
        return round((x / total) * 100, 1) if total else 0.0

    return {
        "total": total,
        "outcomes": {
            "successful": by_outcome.get("successful", 0),
            "failed": by_outcome.get("failed", 0),
            "misleading_success": by_outcome.get("misleading_success", 0),
            "inconclusive": by_outcome.get("inconclusive", 0),
        },
        "percentages": {
            "successful": pct(by_outcome.get("successful", 0)),
            "failed": pct(by_outcome.get("failed", 0)),
            "misleading_success": pct(by_outcome.get("misleading_success", 0)),
            "inconclusive": pct(by_outcome.get("inconclusive", 0)),
        },
        "top_failure_categories": by_category[:10],
        "reliability_by_intent": by_intent,
        "trend": trend,
    }
@router.post("/interactions/{conv_id}/analyze")
def analyze_one(conv_id: str):
    result = analyze_and_store(conv_id)
    if result.get("status") == "not_found":
        raise HTTPException(status_code=404, detail="Interaction not found")
    return result

@router.get("/interactions/{conv_id}/report")
def export_report(conv_id: str):
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id=?", (conv_id,)).fetchone()
    if not conv:
        conn.close()
        raise HTTPException(status_code=404, detail="Interaction not found")
    messages = [dict(r) for r in conn.execute(
        "SELECT role, content, timestamp FROM messages WHERE conversation_id=? ORDER BY timestamp",
        (conv_id,)
    ).fetchall()]
    spans = [dict(r) | {"attributes": json_load(r["attributes"], {})}
             for r in conn.execute(
                 "SELECT * FROM spans WHERE conversation_id=? ORDER BY started_at", (conv_id,)
             ).fetchall()]
    failures = [dict(r) for r in conn.execute(
        "SELECT failure_type, severity, confidence, diagnosis FROM failures WHERE conversation_id=?",
        (conv_id,)
    ).fetchall()]
    evals = [dict(r) | {"evidence_span_ids": json_load(r["evidence_span_ids"], [])}
             for r in conn.execute(
                 "SELECT metric_name, score, rationale, confidence FROM evaluations WHERE conversation_id=?",
                 (conv_id,)
             ).fetchall()]
    rule = None
    if conv["expected_rule_id"]:
        rr = conn.execute("SELECT * FROM business_rules WHERE id=?", (conv["expected_rule_id"],)).fetchone()
        rule = dict(rr) if rr else None
    conn.close()

    c = dict(conv)
    report = {
        "report_meta": {
            "generated_at": datetime.utcnow().isoformat() + "Z",
            "platform": "DRISHTI",
            "interaction_id": conv_id,
        },
        "summary": {
            "outcome": c["outcome"],
            "failure_category": c["failure_category"],
            "intent": c["intent"],
            "channel": c["channel"],
            "started_at": c["started_at"],
        },
        "conversation": {
            "customer_request": c["customer_request"],
            "agent_response": c["agent_response"],
            "messages": messages,
        },
        "evidence": {
            "agent_claim": c["claim"],
            "actual_evidence": json_load(c["actual_evidence"], {}),
        },
        "failure_analysis": {
            "explanation": c["failure_explanation"],
            "recommended_correction": c["recommended_correction"],
            "rule": rule,
            "failures": failures,
        },
        "evaluations": evals,
        "trace": {
            "spans": spans,
        },
    }
    return JSONResponse(
        content=report,
        headers={"Content-Disposition": f'attachment; filename="drishti-report-{conv_id}.json"'},
    )