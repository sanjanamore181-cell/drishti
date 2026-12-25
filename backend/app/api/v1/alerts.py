from fastapi import APIRouter, HTTPException
from app.db import get_connection
from app.services.anomaly import run_anomaly_check

router = APIRouter()

@router.get("/alerts")
def list_alerts(status: str = None):
    conn = get_connection()
    if status:
        rows = conn.execute(
            "SELECT * FROM alerts WHERE status=? ORDER BY created_at DESC", (status,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM alerts ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

@router.post("/alerts/check")
def check_alerts():
    triggered = run_anomaly_check()
    return {"triggered": triggered, "count": len(triggered)}

@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge(alert_id: int):
    conn = get_connection()
    cur = conn.execute(
        "UPDATE alerts SET status='acknowledged' WHERE id=?", (alert_id,)
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"acknowledged": True}

@router.post("/alerts/{alert_id}/resolve")
def resolve(alert_id: int):
    conn = get_connection()
    cur = conn.execute(
        "UPDATE alerts SET status='resolved' WHERE id=?", (alert_id,)
    )
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"resolved": True}