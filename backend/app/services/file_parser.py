import csv
import io
import json
from pathlib import Path

def parse_csv_bytes(content: bytes) -> list[dict]:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    return [dict(r) for r in reader if any((v or "").strip() for v in r.values())]

def parse_json_bytes(content: bytes) -> list[dict]:
    data = json.loads(content.decode("utf-8"))
    if isinstance(data, dict):
        for key in ("conversations", "records", "rows", "data", "items"):
            if key in data and isinstance(data[key], list):
                return [dict(r) if isinstance(r, dict) else {"value": r} for r in data[key]]
        return [data]
    if isinstance(data, list):
        return [dict(r) if isinstance(r, dict) else {"value": r} for r in data]
    return []

def parse_txt_bytes(content: bytes) -> list[dict]:
    text = content.decode("utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return [{"line": ln} for ln in lines]

def parse_xlsx_bytes(content: bytes) -> list[dict]:
    try:
        from openpyxl import load_workbook
    except ImportError:
        raise ValueError("Excel support requires 'openpyxl'. Install it and retry.")
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    rows_out = []
    for ws in wb.worksheets:
        headers = None
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                headers = [str(h).strip() if h is not None else f"col_{j}" for j, h in enumerate(row)]
                continue
            if row is None or all(c is None or str(c).strip() == "" for c in row):
                continue
            record = {}
            for j, c in enumerate(row):
                key = headers[j] if headers and j < len(headers) else f"col_{j}"
                record[key] = c if c is not None else ""
            rows_out.append(record)
    return rows_out

def parse_pdf_bytes(content: bytes) -> list[dict]:
    try:
        from pypdf import PdfReader
    except ImportError:
        raise ValueError("PDF support requires 'pypdf'. Install it and retry.")
    reader = PdfReader(io.BytesIO(content))
    pages = []
    for page in reader.pages:
        try:
            txt = page.extract_text() or ""
        except Exception:
            txt = ""
        if txt.strip():
            pages.append(txt.strip())
    full = "\n\n".join(pages)
    return [{"text": full}] if full.strip() else []

def parse_docx_bytes(content: bytes) -> list[dict]:
    try:
        from docx import Document
    except ImportError:
        raise ValueError("DOCX support requires 'python-docx'. Install it and retry.")
    doc = Document(io.BytesIO(content))
    parts = []
    for p in doc.paragraphs:
        if p.text.strip():
            parts.append(p.text.strip())
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells]
            parts.append(" | ".join(cells))
    full = "\n".join(parts)
    return [{"text": full}] if full.strip() else []

def parse_any_file(filename: str, content: bytes) -> tuple[list[dict], str]:
    """Returns (rows, detected_format). Raises ValueError on unsupported/empty."""
    name = (filename or "").lower()
    ext = Path(name).suffix
    if ext == ".csv":
        return parse_csv_bytes(content), "csv"
    if ext == ".json":
        return parse_json_bytes(content), "json"
    if ext == ".txt":
        return parse_txt_bytes(content), "txt"
    if ext in (".xlsx", ".xlsm"):
        return parse_xlsx_bytes(content), "xlsx"
    if ext == ".pdf":
        return parse_pdf_bytes(content), "pdf"
    if ext == ".docx":
        return parse_docx_bytes(content), "docx"
    try:
        return parse_json_bytes(content), "json"
    except Exception:
        pass
    try:
        rows = parse_csv_bytes(content)
        if rows:
            return rows, "csv"
    except Exception:
        pass
    return parse_txt_bytes(content), "txt"