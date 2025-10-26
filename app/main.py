from fastapi import FastAPI, UploadFile, File, Form, HTTPException, BackgroundTasks, Request, Depends
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid, time, os
from pathlib import Path
from . import storage, extractors, rules, retriever, db, llm
from pydantic import BaseModel
from typing import List, Optional

API_KEY = os.getenv('API_KEY')  # simple API key protection for demo

app = FastAPI(title="Contract Intelligence API - Complete", version="0.2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=['*'],
    allow_methods=['*'],
    allow_headers=['*'],
)

DATA_DIR = Path(__file__).resolve().parent.parent / 'data'
DATA_DIR.mkdir(exist_ok=True)

METRICS = {'ingest_count': 0, 'extract_count': 0, 'ask_count': 0, 'audit_count': 0}

def require_api_key(request: Request):
    if not API_KEY:
        return True  # no key configured in demo mode
    key = request.headers.get('x-api-key') or request.query_params.get('api_key')
    if key != API_KEY:
        raise HTTPException(status_code=401, detail='Unauthorized')
    return True

class IngestResponse(BaseModel):
    document_ids: List[str]

@app.on_event('startup')
def startup():
    db.init_db()
    retriever.init_index()  # build index if docs present
    llm.init_llm()  # initialize embeddings model if configured

@app.post("/ingest", response_model=IngestResponse)
async def ingest(files: List[UploadFile] = File(...), background_tasks: BackgroundTasks = None, webhook_url: Optional[str] = Form(None), _=Depends(require_api_key)):
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")
    ids = []
    for f in files:
        content = await f.read()
        doc_id = str(uuid.uuid4())
        save_path = DATA_DIR / f"{doc_id}.pdf"
        save_path.write_bytes(content)
        text = storage.extract_text_from_pdf(save_path)
        meta = {
            'filename': f.filename,
            'size': len(content),
            'ingested_at': int(time.time())
        }
        db.save_document(doc_id, meta, text)
        ids.append(doc_id)
        METRICS['ingest_count'] += 1
    # rebuild retriever index after ingest (simple approach)
    retriever.invalidate_index()
    retriever.init_index()
    # trigger webhook if provided
    if webhook_url:
        background_tasks.add_task(storage.post_webhook, webhook_url, {'event':'ingest_complete','document_ids': ids})
    return {"document_ids": ids}

class ExtractRequest(BaseModel):
    document_id: str

@app.post("/extract")
def extract_body(payload: ExtractRequest, _=Depends(require_api_key)):
    METRICS['extract_count'] += 1
    doc = db.get_document(payload.document_id)
    if not doc:
        raise HTTPException(404, "document not found")
    text = doc['text']
    fields = extractors.extract_structured_fields(text)
    return fields

class AskRequest(BaseModel):
    question: str
    top_k: Optional[int] = 3
    synthesize: Optional[bool] = False  # if true, call LLM to synthesize answer

@app.post("/ask")
def ask(payload: AskRequest, _=Depends(require_api_key)):
    METRICS['ask_count'] += 1
    if payload.synthesize and not llm.available():
        raise HTTPException(503, 'LLM not configured; set OPENAI_API_KEY or enable sentence-transformers model')
    results = retriever.answer_question(payload.question, top_k=payload.top_k, synthesize=payload.synthesize)
    return results

@app.get("/ask/stream")
def ask_stream(question: str, top_k: int = 3, _=Depends(require_api_key)):
    METRICS['ask_count'] += 1
    gen = retriever.stream_answer(question, top_k=top_k)
    return StreamingResponse(gen, media_type='text/event-stream')

class AuditRequest(BaseModel):
    document_id: str

@app.post("/audit")
def audit(payload: AuditRequest, _=Depends(require_api_key)):
    METRICS['audit_count'] += 1
    doc = db.get_document(payload.document_id)
    if not doc:
        raise HTTPException(404, "document not found")
    findings = rules.run_audit_rules(payload.document_id, doc['text'])
    return {'findings': findings}

@app.post("/webhook/events")
def webhook_events(payload: dict):
    print("WEBHOOK EVENT RECEIVED:", payload)
    return {'ok': True}

@app.get('/healthz')
def healthz():
    return {'status': 'ok'}

@app.get('/metrics')
def metrics(_=Depends(require_api_key)):
    return METRICS
