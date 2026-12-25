# Heuristic column-name detection for uploaded files (CSV/Excel/JSON rows)
QUESTION_HINTS = ["question", "query", "customer", "user", "message", "request", "prompt", "input", "ticket", "complaint", "ask"]
ANSWER_HINTS = ["answer", "response", "reply", "output", "agent", "assistant", "bot", "completion", "result", "text"]
CONTEXT_HINTS = ["context", "source", "document", "doc", "kb", "knowledge", "retrieval", "evidence", "tool", "tool_result", "reference", "ground"]
REFERENCE_HINTS = ["expected", "reference", "ground_truth", "correct", "gold", "label", "true_answer"]
TIMESTAMP_HINTS = ["time", "date", "created", "timestamp", "started", "at"]
ID_HINTS = ["id", "conversation_id", "interaction_id", "ticket_id", "session"]

def _score(name: str, hints: list[str]) -> int:
    lname = (name or "").lower()
    score = 0
    for h in hints:
        if h in lname:
            score += 2
    return score

def detect_mapping(rows: list[dict]) -> dict:
    """Best-guess mapping from columns to semantic roles."""
    if not rows:
        return {}
    columns = list(rows[0].keys())
    mapping = {
        "id_col": None,
        "question_col": None,
        "answer_col": None,
        "context_col": None,
        "reference_col": None,
        "timestamp_col": None,
        "unmapped": [],
    }

    def best(candidates_hints, exclude=()):
        best_col, best_score = None, 0
        for c in columns:
            if c in exclude:
                continue
            sc = _score(c, candidates_hints)
            if sc > best_score:
                best_col, best_score = c, sc
        return best_col

    mapping["id_col"] = best(ID_HINTS)
    mapping["question_col"] = best(QUESTION_HINTS, exclude=(mapping["id_col"],))
    mapping["answer_col"] = best(ANSWER_HINTS, exclude=(mapping["id_col"], mapping["question_col"]))
    mapping["context_col"] = best(CONTEXT_HINTS, exclude=(mapping["id_col"], mapping["question_col"], mapping["answer_col"]))
    mapping["reference_col"] = best(REFERENCE_HINTS, exclude=tuple(filter(None, [mapping["id_col"], mapping["question_col"], mapping["answer_col"], mapping["context_col"]])))
    mapping["timestamp_col"] = best(TIMESTAMP_HINTS, exclude=tuple(filter(None, [mapping["id_col"], mapping["question_col"], mapping["answer_col"], mapping["context_col"], mapping["reference_col"]])))

    used = {mapping[k] for k in ("id_col", "question_col", "answer_col", "context_col", "reference_col", "timestamp_col") if mapping[k]}
    mapping["unmapped"] = [c for c in columns if c not in used]
    return mapping