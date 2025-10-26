from fastapi.testclient import TestClient
from app.main import app
import io, os, json

client = TestClient(app)

def test_health():
    r = client.get('/healthz')
    assert r.status_code == 200

def test_ingest_and_extract_and_audit():
    files = {'files': ('sample.txt', b'This is a sample contract. Governing Law: New York. Auto-renew every 30 days.', 'application/pdf')}
    r = client.post('/ingest', files=files)
    assert r.status_code == 200
    data = r.json()
    assert 'document_ids' in data and len(data['document_ids'])==1
    doc_id = data['document_ids'][0]
    r2 = client.post('/extract', json={'document_id': doc_id})
    assert r2.status_code == 200
    assert 'governing_law' in r2.json()
    r3 = client.post('/audit', json={'document_id': doc_id})
    assert r3.status_code == 200
    assert 'findings' in r3.json()
