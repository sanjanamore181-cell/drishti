from fastapi import APIRouter
from app.db import get_connection

router = APIRouter()

@router.get("/analytics/overview")
def overview():
    conn = get_connection()
    conv_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
    fail_count = conn.execute("SELECT COUNT(*) FROM failures WHERE severity='high'").fetchone()[0]
    by_type = conn.execute("SELECT failure_type, COUNT(*) as c FROM failures GROUP BY failure_type").fetchall()
    latency = conn.execute("SELECT AVG(duration_ms) FROM spans").fetchone()[0] or 0
    tokens = conn.execute("SELECT SUM(CAST(json_extract(attributes,'$.output_tokens') AS INTEGER)) FROM spans WHERE span_type='llm'").fetchone()[0] or 0
    conn.close()
    return {
        "conversations": conv_count,
        "high_severity_failures": fail_count,
        "failures_by_type": {r["failure_type"]: r["c"] for r in by_type},
        "avg_span_latency_ms": round(latency or 0, 1),
        "total_output_tokens": tokens,
    }
