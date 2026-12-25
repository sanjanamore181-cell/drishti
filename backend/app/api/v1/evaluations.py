from fastapi import APIRouter, HTTPException
from app.evaluators.judge import judge_conversation
from app.db import get_connection, json_load

router = APIRouter()

@router.post("/evaluations/{conversation_id}/run")
def run_judge(conversation_id: str):
    conn = get_connection()
    conv = conn.execute("SELECT id FROM conversations WHERE id=?", (conversation_id,)).fetchone()
    conn.close()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    result = judge_conversation(conversation_id)
    if result.get("status") == "judge_failed":
        raise HTTPException(status_code=502, detail=result.get("error", "judge failed"))
    return result

@router.get("/evaluations/{conversation_id}")
def get_evaluations(conversation_id: str):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM evaluations WHERE conversation_id=?", (conversation_id,)
    ).fetchall()
    conn.close()
    return [dict(r) | {"evidence_span_ids": json_load(r["evidence_span_ids"], [])} for r in rows]