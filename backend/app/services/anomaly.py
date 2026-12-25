from app.db import get_connection

# Thresholds (configurable)
THRESHOLDS = {
    "misleading_success_rate": 15.0,   # % — above this = warning
    "failure_rate": 25.0,              # % — above this = critical
    "inconclusive_rate": 10.0,         # % — above this = info
    "min_sample_size": 5,              # need at least N interactions to trigger
}

def compute_rates(conn) -> dict:
    total = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] or 0
    if total == 0:
        return {"total": 0}
    rows = conn.execute(
        "SELECT outcome, COUNT(*) c FROM conversations GROUP BY outcome"
    ).fetchall()
    counts = {r["outcome"]: r["c"] for r in rows}
    return {
        "total": total,
        "successful": counts.get("successful", 0),
        "failed": counts.get("failed", 0),
        "misleading": counts.get("misleading_success", 0),
        "inconclusive": counts.get("inconclusive", 0),
        "misleading_rate": round(counts.get("misleading_success", 0) / total * 100, 1),
        "failure_rate": round(counts.get("failed", 0) / total * 100, 1),
        "inconclusive_rate": round(counts.get("inconclusive", 0) / total * 100, 1),
    }

def run_anomaly_check() -> list[dict]:
    conn = get_connection()
    try:
        rates = compute_rates(conn)
        if rates["total"] < THRESHOLDS["min_sample_size"]:
            return []
        triggered = []

        def fire(alert_type, severity, message, value, threshold):
            # avoid duplicate open alerts with same type & message
            existing = conn.execute(
                "SELECT id FROM alerts WHERE alert_type=? AND status='open'",
                (alert_type,),
            ).fetchone()
            if existing:
                return
            conn.execute(
                """INSERT INTO alerts(alert_type, severity, message, metric_value, threshold)
                   VALUES (?,?,?,?,?)""",
                (alert_type, severity, message, value, threshold),
            )
            triggered.append({"type": alert_type, "severity": severity, "message": message})

        if rates["failure_rate"] > THRESHOLDS["failure_rate"]:
            fire(
                "high_failure_rate", "critical",
                f"Failure rate is {rates['failure_rate']}% (threshold {THRESHOLDS['failure_rate']}%).",
                rates["failure_rate"], THRESHOLDS["failure_rate"],
            )

        if rates["misleading_rate"] > THRESHOLDS["misleading_success_rate"]:
            fire(
                "high_misleading_rate", "warning",
                f"Misleading success rate is {rates['misleading_rate']}% — customers may be receiving wrong answers.",
                rates["misleading_rate"], THRESHOLDS["misleading_success_rate"],
            )

        if rates["inconclusive_rate"] > THRESHOLDS["inconclusive_rate"]:
            fire(
                "high_inconclusive_rate", "info",
                f"Inconclusive rate is {rates['inconclusive_rate']}% — consider adding more tool evidence.",
                rates["inconclusive_rate"], THRESHOLDS["inconclusive_rate"],
            )

        conn.commit()
        return triggered
    finally:
        conn.close()