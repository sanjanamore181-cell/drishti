from fastapi import APIRouter
from app.db import get_connection

router = APIRouter()

@router.get("/failures")
def list_failures():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM failures ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.get("/failures/{conversation_id}")
def failures_for_conv(conversation_id: str):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM failures WHERE conversation_id=?", (conversation_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
