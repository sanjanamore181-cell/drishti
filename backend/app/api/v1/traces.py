from fastapi import APIRouter, HTTPException, Request
from app.models import TraceIn
from app.services.ingestion import ingest_trace
from app.config import MAX_PAYLOAD_BYTES
from app.db import get_connection, json_load

router = APIRouter()

@router.post("/traces", status_code=202)
async def create_trace(payload: TraceIn, request: Request):
    body = await request.body()
    if len(body) > MAX_PAYLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Payload too large")
    return ingest_trace(payload)

@router.get("/traces")
def list_traces():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM conversations ORDER BY started_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/traces/{conversation_id}")
def get_trace(conversation_id: str):
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
    if not conv:
        conn.close()
        raise HTTPException(status_code=404, detail="Conversation not found")
    spans = conn.execute("SELECT * FROM spans WHERE conversation_id=? ORDER BY started_at", (conversation_id,)).fetchall()
    fails = conn.execute("SELECT * FROM failures WHERE conversation_id=?", (conversation_id,)).fetchall()
    evals = conn.execute("SELECT * FROM evaluations WHERE conversation_id=?", (conversation_id,)).fetchall()
    conn.close()
    return {
        "conversation": dict(conv),
        "spans": [dict(s) | {"attributes": json_load(s["attributes"], {})} for s in spans],
        "failures": [dict(f) for f in fails],
        "evaluations": [dict(e) | {"evidence_span_ids": json_load(e["evidence_span_ids"], [])} for e in evals],
    }

    # ---- Span waterfall for trace explorer ----
@router.get("/traces/{conversation_id}/waterfall")
def waterfall(conversation_id: str):
    conn = get_connection()
    conv = conn.execute("SELECT * FROM conversations WHERE id=?", (conversation_id,)).fetchone()
    if not conv:
        conn.close()
        raise HTTPException(status_code=404, detail="Conversation not found")
    spans = [dict(r) | {"attributes": json_load(r["attributes"], {})}
             for r in conn.execute(
                 "SELECT * FROM spans WHERE conversation_id=? ORDER BY started_at", (conversation_id,)
             ).fetchall()]
    conn.close()
    return {"conversation": dict(conv), "spans": spans}
