from fastapi import APIRouter, BackgroundTasks
from app.db import get_connection
from app.services.ai_analyzer import analyze_and_store

router = APIRouter()

@router.get("/analytics/accuracy")
def accuracy_report():
    conn = get_connection()
    total = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] or 0

    by_outcome = {r["outcome"]: r["c"] for r in conn.execute(
        "SELECT outcome, COUNT(*) c FROM conversations GROUP BY outcome"
    ).fetchall()}

    eval_rows = conn.execute(
        "SELECT metric_name, AVG(score) avg_score, COUNT(*) c FROM evaluations WHERE score IS NOT NULL GROUP BY metric_name"
    ).fetchall()
    metrics = {r["metric_name"]: {"avg": round(r["avg_score"], 2), "count": r["c"]} for r in eval_rows}

    fail_rows = conn.execute(
        "SELECT failure_type, COUNT(*) c FROM failures GROUP BY failure_type ORDER BY c DESC"
    ).fetchall()
    failure_types = [{"type": r["failure_type"], "count": r["c"]} for r in fail_rows]

    intent_rows = conn.execute(
        "SELECT intent, outcome, COUNT(*) c FROM conversations GROUP BY intent, outcome"
    ).fetchall()
    by_intent: dict[str, dict] = {}
    for r in intent_rows:
        intent = r["intent"] or "Unknown"
        by_intent.setdefault(intent, {"successful": 0, "total": 0})
        by_intent[intent]["total"] += r["c"]
        if r["outcome"] == "successful":
            by_intent[intent]["successful"] += r["c"]
    intent_list = [
        {"intent": k, "accuracy": round(v["successful"] / v["total"] * 100, 1) if v["total"] else 0, "total": v["total"]}
        for k, v in by_intent.items()
    ]

    conn.close()

    successful = by_outcome.get("successful", 0)
    misleading = by_outcome.get("misleading_success", 0)
    failed = by_outcome.get("failed", 0)

    return {
        "total": total,
        "overall_accuracy": round(successful / total * 100, 1) if total else 0,
        "misleading_rate": round(misleading / total * 100, 1) if total else 0,
        "failure_rate": round(failed / total * 100, 1) if total else 0,
        "outcomes": by_outcome,
        "metrics": metrics,
        "failure_types": failure_types,
        "accuracy_by_intent": intent_list,
    }

@router.post("/analytics/accuracy/reanalyze-all")
def reanalyze_all(background: BackgroundTasks, only_inconclusive: bool = True):
    conn = get_connection()
    if only_inconclusive:
        rows = conn.execute(
            "SELECT id FROM conversations WHERE outcome='inconclusive' OR outcome IS NULL"
        ).fetchall()
    else:
        rows = conn.execute("SELECT id FROM conversations").fetchall()
    ids = [r["id"] for r in rows]
    conn.close()

    def _run():
        for cid in ids:
            analyze_and_store(cid)

    background.add_task(_run)
    return {"queued": len(ids), "only_inconclusive": only_inconclusive}