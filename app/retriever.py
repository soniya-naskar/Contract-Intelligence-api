from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from . import db, llm
import numpy as np, html, time, os, json

_use_faiss = False
_index = None
_chunks = []
_vectors = None

def init_index():
    global _use_faiss, _index, _chunks, _vectors
    _chunks = db.all_text_chunks()
    texts = [c[3] for c in _chunks]
    if llm.available():
        try:
            vecs = llm.embed_texts(texts)
            import faiss
            dim = len(vecs[0])
            _index = faiss.IndexFlatIP(dim)
            import numpy as np
            arr = np.array(vecs).astype('float32')
            # normalize for cosine
            faiss.normalize_L2(arr)
            _index.add(arr)
            _vectors = arr
            _use_faiss = True
            return
        except Exception as e:
            # fallback to TF-IDF
            _use_faiss = False
    # TF-IDF fallback
    if texts:
        _tfidf = TfidfVectorizer(stop_words='english').fit_transform(texts)
        _vectors = _tfidf
    else:
        _vectors = None

def invalidate_index():
    global _index, _vectors, _chunks
    _index = None
    _vectors = None
    _chunks = []

def answer_question(question, top_k=3, synthesize=False):
    global _index, _vectors, _chunks
    if _vectors is None:
        init_index()
    if _vectors is None:
        return {'answer':'', 'citations':[]}
    if _use_faiss and llm.available():
        qv = llm.embed_texts([question])[0]
        import numpy as np
        arr = np.array([qv]).astype('float32')
        import faiss
        faiss.normalize_L2(arr)
        D, I = _index.search(arr, top_k)
        idx = I[0].tolist()
        sims = D[0].tolist()
    else:
        vec_q = TfidfVectorizer(stop_words='english').fit_transform([question])
        sims = cosine_similarity(vec_q, _vectors).flatten()
        idx = sims.argsort()[::-1][:top_k]
    snippets = []
    citations = []
    for rank, i in enumerate(idx):
        try:
            score = float(sims[rank]) if not _use_faiss else float(sims[rank])
            meta = {'document_id': _chunks[i][0], 'start': _chunks[i][1], 'end': _chunks[i][2]}
            text = _chunks[i][3]
            snippets.append(text.strip())
            citations.append({'document_id': meta['document_id'], 'start': meta['start'], 'end': meta['end'], 'score': score})
        except Exception:
            continue
    answer = '\n\n'.join(snippets)
    if synthesize and llm.available():
        answer = llm.synthesize_answer(question, snippets)
    return {'answer': answer, 'citations': citations}

def stream_answer(question, top_k=3):
    res = answer_question(question, top_k=top_k)
    answer = res['answer']
    for token in answer.split():
        data = f"data: {html.escape(token)}\n\n"
        yield data
    yield f"data: [CITATIONS] {json.dumps(res['citations'])}\n\n"
