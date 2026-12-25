import json
from app.services.llm_client import call_gemini

MAPPER_PROMPT = """You are given columns and a few sample rows from an uploaded file.
Identify which column contains:
- the customer question / user input
- the agent answer / bot response
- any supporting context / tool result / evidence
- any ground truth / expected answer
- a timestamp (if present)
- a conversation or interaction ID (if present)

Columns: {columns}
Sample rows (first 3): {sample}

Return ONLY JSON:
{{
  "id_col": "<column name or null>",
  "question_col": "<column name or null>",
  "answer_col": "<column name or null>",
  "context_col": "<column name or null>",
  "reference_col": "<column name or null>",
  "timestamp_col": "<column name or null>"
}}
"""

def ai_detect_mapping(rows: list[dict]) -> dict:
    if not rows:
        return {}
    columns = list(rows[0].keys())
    sample = rows[:3]
    prompt = MAPPER_PROMPT.format(
        columns=json.dumps(columns, ensure_ascii=False),
        sample=json.dumps(sample, ensure_ascii=False, default=str)[:4000],
    )
    try:
        result = call_gemini(prompt)
        if isinstance(result, dict):
            return result
    except Exception:
        pass
    return {}