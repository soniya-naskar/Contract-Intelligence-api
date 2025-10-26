# Simple evaluation script that calls local /ask endpoint and scores whether expected token appears in answer
import requests, json
Q = json.load(open('qa_dataset.json'))
base = 'http://localhost:8000'
for q in Q:
    r = requests.post(base + '/ask', json={'question': q['question'], 'top_k': 3})
    ans = r.json().get('answer','').lower()
    hit = q['expected_contains'] in ans
    print(q['id'], 'HIT' if hit else 'MISS', '->', ans[:200].replace('\n',' '))
