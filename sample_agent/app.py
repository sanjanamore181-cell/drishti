import httpx
import asyncio
from datetime import datetime, timezone

API_URL = "http://127.0.0.1:8000/v1/traces"

def now():
    return datetime.now(timezone.utc).isoformat()

async def send_trace(conversation_id: str, status: str, spans: list):
    payload = {
        "conversation_id": conversation_id,
        "status": status,
        "started_at": now(),
        "spans": spans,
    }
    async with httpx.AsyncClient() as client:
        r = await client.post(API_URL, json=payload)
        print(conversation_id, "->", r.status_code, r.json())

async def scenario_success(conv_id: str):
    t0 = now()
    spans = [
        {"id": f"{conv_id}_s1", "parent": None, "type": "agent", "name": "agent_turn",
         "status": "ok", "duration_ms": 1800, "started_at": t0, "attributes": {}},
        {"id": f"{conv_id}_s2", "parent": f"{conv_id}_s1", "type": "llm", "name": "llm_call",
         "status": "ok", "duration_ms": 800, "started_at": t0,
         "attributes": {"model": "gemini-1.5-flash", "input_tokens": 300, "output_tokens": 60}},
        {"id": f"{conv_id}_s3", "parent": f"{conv_id}_s1", "type": "tool", "name": "lookup_order",
         "status": "ok", "duration_ms": 900, "started_at": t0,
         "attributes": {"tool_name": "lookup_order", "tool_result": {"order_id": "ORD-1001", "status": "shipped"}, "retry_count": 0}},
    ]
    await send_trace(conv_id, "resolved", spans)

async def scenario_timeout(conv_id: str):
    t0 = now()
    spans = [
        {"id": f"{conv_id}_s1", "parent": None, "type": "agent", "name": "agent_turn",
         "status": "ok", "duration_ms": 6500, "started_at": t0, "attributes": {}},
        {"id": f"{conv_id}_s2", "parent": f"{conv_id}_s1", "type": "llm", "name": "llm_call",
         "status": "ok", "duration_ms": 700, "started_at": t0,
         "attributes": {"model": "gemini-1.5-flash", "input_tokens": 320, "output_tokens": 70}},
        {"id": f"{conv_id}_s3", "parent": f"{conv_id}_s1", "type": "tool", "name": "lookup_order",
         "status": "timeout", "duration_ms": 6200, "started_at": t0,
         "attributes": {"tool_name": "lookup_order", "retry_count": 2,
                        "args": {"order_id": "ORD-1042"}}},
    ]
    await send_trace(conv_id, "failed", spans)

async def scenario_empty_llm(conv_id: str):
    t0 = now()
    spans = [
        {"id": f"{conv_id}_s1", "parent": None, "type": "agent", "name": "agent_turn",
         "status": "ok", "duration_ms": 1200, "started_at": t0, "attributes": {}},
        {"id": f"{conv_id}_s2", "parent": f"{conv_id}_s1", "type": "llm", "name": "llm_call",
         "status": "ok", "duration_ms": 1100, "started_at": t0,
         "attributes": {"model": "gemini-1.5-flash", "input_tokens": 200, "output_tokens": 0}},
    ]
    await send_trace(conv_id, "failed", spans)

async def main():
    await scenario_success("conv_success_001")
    await scenario_timeout("conv_timeout_001")
    await scenario_empty_llm("conv_empty_001")

if __name__ == "__main__":
    asyncio.run(main())