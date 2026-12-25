from fastapi import APIRouter, UploadFile, File, HTTPException, BackgroundTasks
from app.services.importer import universal_import
from app.db import get_connection
from app.services.ai_analyzer import analyze_and_store

router = APIRouter()

def run_ai_analysis(conversation_ids: list[str]):
    for cid in conversation_ids:
        analyze_and_store(cid)

@router.post("/import")
async def import_file(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    run_ai: bool = True,
):
    content = await file.read()
    if len(content) > 20_000_000:
        raise HTTPException(status_code=413, detail="File too large (max 20MB)")
    name = file.filename or "upload"
    try:
        result = universal_import(name, content)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Import failed: {e}")

    if run_ai and result.get("imported"):
        conn = get_connection()
        ids = [r["id"] for r in conn.execute(
            "SELECT id FROM conversations ORDER BY updated_at DESC LIMIT ?",
            (result["imported"],),
        ).fetchall()]
        conn.close()
        background.add_task(run_ai_analysis, ids)
        result["ai_queued"] = len(ids)

    return result