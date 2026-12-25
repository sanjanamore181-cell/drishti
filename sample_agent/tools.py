import asyncio

async def lookup_order(order_id: str) -> dict:
    await asyncio.sleep(0.2)
    return {"order_id": order_id, "status": "shipped", "eta": "2026-12-28"}

async def check_refund_policy(product_id: str) -> dict:
    await asyncio.sleep(0.1)
    return {"policy": "30-day refund", "source_doc": "refund_policy_v2.md"}