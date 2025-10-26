from PyPDF2 import PdfReader
import requests, traceback

def extract_text_from_pdf(path):
    try:
        reader = PdfReader(str(path))
        texts = []
        for p in reader.pages:
            try:
                texts.append(p.extract_text() or '')
            except Exception:
                texts.append('')
        return '\n\n'.join(texts)
    except Exception as e:
        print('PDF read error', e)
        return ''

def post_webhook(url, payload):
    try:
        requests.post(url, json=payload, timeout=5)
    except Exception as e:
        print('webhook post failed', e)
        traceback.print_exc()
