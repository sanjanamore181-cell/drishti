from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.db import get_connection

router = APIRouter()

class ImprovementIn(BaseModel):
    title: str
    change_type: Optional[str] = "Prompt Update"
    related_failure: Optional[str] = ""
    change_summary: Optional[str] = ""
    status: Optional[str] = "Planned"
    passed_count: Optional[int] = 0
    total_count: Optional[int] = 0
    retest_score: Optional[int] = 0

@router.get("/improvements")
def list_improvements():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM improvements ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/improvements")
def create_improvement(item: ImprovementIn):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO improvements(title, change_type, related_failure, change_summary,
           status, passed_count, total_count, retest_score)
           VALUES (?,?,?,?,?,?,?,?)""",
        (item.title, item.change_type, item.related_failure, item.change_summary,
         item.status, item.passed_count, item.total_count, item.retest_score),
    )
    conn.commit()
    rid = cur.lastrowid
    row = conn.execute("SELECT * FROM improvements WHERE id=?", (rid,)).fetchone()
    conn.close()
    return dict(row)

@router.post("/improvements/{imp_id}/retest")
def retest(imp_id: int, passed: int = 0, total: int = 0):
    conn = get_connection()
    score = int((passed / total) * 100) if total else 0
    cur = conn.execute(
        """UPDATE improvements SET passed_count=?, total_count=?, retest_score=?,
           updated_at=datetime('now') WHERE id=?""",
        (passed, total, score, imp_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Improvement not found")
    row = conn.execute("SELECT * FROM improvements WHERE id=?", (imp_id,)).fetchone()
    conn.close()
    return dict(row)