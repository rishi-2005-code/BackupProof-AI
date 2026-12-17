from fastapi import APIRouter, File, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool
from backend.engine.plan_ingestion import ingest_pdf, MAX_BYTES

router = APIRouter()

@router.post('/api/plan-ingestion')
async def upload_plan(file: UploadFile = File(...)):
    try:
        raw = await file.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise HTTPException(413, 'PDF exceeds 5 MiB limit.')
        try:
            return await run_in_threadpool(ingest_pdf, raw)
        except ValueError as exc:
            # Avoid exposing parser-internal details to the client.
            message = str(exc)
            allowed = ('Upload a valid PDF', 'Encrypted PDFs', 'PDF must contain', 'Extracted text', 'PDF could not be read')
            raise HTTPException(422, message if message.startswith(allowed) else 'PDF could not be read.') from exc
    finally:
        await file.close()
