from app.db import get_connection, json_dump
from app.services.redaction import redact_obj
from app.evaluators.rules import evaluate_span
from app.models import TraceIn

def ingest_trace(payload: TraceIn) -> dict:
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO conversations(id, status, started_at, ended_at) VALUES (?,?,?,?)",
            (payload.conversation_id, payload.status, payload.started_at, payload.ended_at),
        )
        for sp in payload.spans:
            attrs = redact_obj(sp.attributes)
            conn.execute(
                """INSERT OR REPLACE INTO spans
                   (id, conversation_id, parent_span_id, span_type, name, status, duration_ms, attributes, started_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (sp.id, payload.conversation_id, sp.parent, sp.type, sp.name,
                 sp.status, sp.duration_ms, json_dump(attrs), sp.started_at),
            )
        conn.commit()

        failures = []
        for sp in payload.spans:
            for fc in evaluate_span(sp.model_dump()):
                conn.execute(
                    """INSERT INTO failures(conversation_id, span_id, failure_type, severity, confidence, diagnosis)
                       VALUES (?,?,?,?,?,?)""",
                    (payload.conversation_id, fc.span_id, fc.failure_type,
                     fc.severity, fc.confidence, fc.diagnosis),
                )
                failures.append(fc.failure_type)
        conn.commit()
        return {"accepted": True, "conversation_id": payload.conversation_id,
                "failures_detected": failures}
    finally:
        conn.close()
