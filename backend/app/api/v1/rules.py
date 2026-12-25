from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional
from app.db import get_connection

router = APIRouter()

class RuleIn(BaseModel):
    rule_code: Optional[str] = None
    name: str
    category: Optional[str] = "General"
    description: Optional[str] = ""
    severity: Optional[str] = "High"
    status: Optional[str] = "Active"

@router.get("/rules")
def list_rules():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM business_rules ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/rules")
def create_rule(rule: RuleIn):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO business_rules(rule_code, name, category, description, severity, status)
           VALUES (?,?,?,?,?,?)""",
        (rule.rule_code, rule.name, rule.category, rule.description, rule.severity, rule.status),
    )
    conn.commit()
    rid = cur.lastrowid
    row = conn.execute("SELECT * FROM business_rules WHERE id=?", (rid,)).fetchone()
    conn.close()
    return dict(row)

@router.put("/rules/{rule_id}")
def update_rule(rule_id: int, rule: RuleIn):
    conn = get_connection()
    cur = conn.execute(
        """UPDATE business_rules SET rule_code=?, name=?, category=?, description=?,
           severity=?, status=?, updated_at=datetime('now') WHERE id=?""",
        (rule.rule_code, rule.name, rule.category, rule.description, rule.severity, rule.status, rule_id),
    )
    conn.commit()
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Rule not found")
    row = conn.execute("SELECT * FROM business_rules WHERE id=?", (rule_id,)).fetchone()
    conn.close()
    return dict(row)

@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int):
    conn = get_connection()
    cur = conn.execute("DELETE FROM business_rules WHERE id=?", (rule_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {"deleted": True}