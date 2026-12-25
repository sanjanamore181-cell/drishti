from fastapi import APIRouter
from app.db import get_connection, json_load

router = APIRouter()

# Prices per 1M tokens (approximate; documented assumption)
PRICES = {
    "gemini-3.5-flash-lite": {"in": 0.075, "out": 0.30},
    "gemini-2.5-flash": {"in": 0.30, "out": 2.50},
    "gemini-1.5-flash": {"in": 0.075, "out": 0.30},
    "default": {"in": 0.10, "out": 0.40},
}

@router.get("/analytics/costs")
def costs():
    conn = get_connection()
    spans = conn.execute(
        "SELECT conversation_id, attributes FROM spans WHERE span_type='llm'"
    ).fetchall()
    total_in = total_out = 0
    per_conv: dict[str, dict] = {}
    by_model: dict[str, dict] = {}
    for s in spans:
        attrs = json_load(s["attributes"], {})
        model = attrs.get("model") or "default"
        i = int(attrs.get("input_tokens") or 0)
        o = int(attrs.get("output_tokens") or 0)
        total_in += i
        total_out += o
        price = PRICES.get(model, PRICES["default"])
        cost = (i / 1_000_000) * price["in"] + (o / 1_000_000) * price["out"]
        per_conv.setdefault(s["conversation_id"], {"in": 0, "out": 0, "cost": 0.0})
        per_conv[s["conversation_id"]]["in"] += i
        per_conv[s["conversation_id"]]["out"] += o
        per_conv[s["conversation_id"]]["cost"] += cost
        by_model.setdefault(model, {"calls": 0, "in": 0, "out": 0, "cost": 0.0})
        by_model[model]["calls"] += 1
        by_model[model]["in"] += i
        by_model[model]["out"] += o
        by_model[model]["cost"] += cost

    conv_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0] or 0
    conn.close()

    total_cost = sum(v["cost"] for v in per_conv.values())
    return {
        "conversations": conv_count,
        "llm_calls": len(spans),
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "total_tokens": total_in + total_out,
        "total_cost_usd": round(total_cost, 4),
        "cost_per_conversation_usd": round(total_cost / conv_count, 6) if conv_count else 0,
        "tokens_per_conversation": round((total_in + total_out) / conv_count, 0) if conv_count else 0,
        "by_model": [
            {"model": m, "calls": v["calls"], "in": v["in"], "out": v["out"], "cost_usd": round(v["cost"], 4)}
            for m, v in by_model.items()
        ],
    }