"""Run from evaluation/ in PaperLens. Stop index writers before copying Chroma."""
import json, os, shutil, tempfile
from pathlib import Path
from collections import defaultdict
from statistics import mean
from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / 'backend' / 'chroma_db'
MODEL = 'sentence-transformers/all-MiniLM-L6-v2'

def score(rank, pages, gold):
    hits = [i for i, key in enumerate(rank[:5], 1) if pages[key] in gold]
    return [int(bool(hits) and hits[0]==1), int(bool(hits)), 1/hits[0] if hits else 0]

def evaluate(c, pid, rows, cases, encode):
    docs = dict(zip(rows['ids'], rows['documents']))
    pages = {k:int(m['page_number']) for k,m in zip(rows['ids'],rows['metadatas'])}
    keys = sorted(docs)
    tf = TfidfVectorizer()
    matrix = tf.fit_transform([docs[k] for k in keys])
    details = []
    for case in cases:
        q, gold = case['question'], set(case['pages'])
        weights = (matrix @ tf.transform([q]).T).toarray().ravel()
        lexical = [keys[i] for i in weights.argsort(kind='stable')[::-1] if weights[i]>0][:20]
        sem = c.query(query_embeddings=[encode(q)], where={'paper_id':pid},
                      n_results=min(20,len(keys)), include=['distances'])['ids'][0]
        fused = defaultdict(float)
        for ranking in (sem, lexical):
            for i,key in enumerate(ranking,1):
                fused[key] += 1/(60+i)
        ranks = {'TF-IDF':lexical,'Chroma':sem,'Hybrid':sorted(fused,key=fused.get,reverse=True)}
        details.append({**case,'results':{name:{'top_pages':[pages[k] for k in rank[:5]],
            'scores':score(rank,pages,gold)} for name,rank in ranks.items()}})
    summary = {}
    for name in details[0]['results']:
        values = [row['results'][name]['scores'] for row in details]
        summary[name] = dict(zip(['Hit@1','Hit@5','MRR@5'],map(mean,zip(*values))))
    return {'paper_id':pid,'model':MODEL,'chunks':len(keys),'summary':summary,'questions':details}

def main():
    if not (SOURCE/'chroma.sqlite3').is_file():
        raise SystemExit(f'No existing index at {SOURCE}. No data changed.')
    os.environ['ANONYMIZED_TELEMETRY']='False'
    import chromadb
    from sentence_transformers import SentenceTransformer
    with tempfile.TemporaryDirectory() as temp:
        snapshot = shutil.copytree(SOURCE,Path(temp)/'copy',symlinks=True)
        if any(p.is_symlink() for p in snapshot.rglob('*')):
            raise SystemExit('Snapshot contains links. Stopping.')
        client = chromadb.PersistentClient(path=str(snapshot))
        c = client.get_collection(name='research_papers',embedding_function=None)
        records = c.get(include=['metadatas'])
        papers = defaultdict(set)
        for m in records['metadatas']:
            papers[m['paper_id']].add(int(m['page_number']))
        if not papers:
            raise SystemExit('No indexed papers found.')
        ids = sorted(papers)
        for i,pid in enumerate(ids,1):
            first = c.get(where={'paper_id':pid},limit=1,include=['documents'])
            print(i, pid, len(papers[pid]),'indexed pages',first['documents'][0][:85].replace('\n',' '))
        choice = input('Paper number: ').strip()
        if not choice.isdigit() or not 1<=int(choice)<=len(ids):
            raise SystemExit('Invalid selection.')
        pid = ids[int(choice)-1]
        rows = c.get(where={'paper_id':pid},include=['documents','metadatas'])
        print('Indexed PDF pages:',sorted(papers[pid]))
        folder = HERE/'local'
        folder.mkdir(exist_ok=True)
        path = folder/('questions-'+pid.encode().hex()+'.json')
        cases = json.loads(path.read_text()) if path.exists() else []
        print(len(cases),'saved. Use known answers from the PDF. Blank question runs evaluation.')
        while True:
            q = input('Question: ').strip()
            if not q: break
            if any(x['question'].casefold()==q.casefold() for x in cases):
                print('Already saved.');continue
            raw = input('Correct PDF page(s), comma separated: ')
            try: gold = set(map(int,raw.split(',')))
            except ValueError: gold = set()
            if not gold or not gold <= papers[pid]:
                print('Invalid pages. Re-enter this question.');continue
            cases.append({'question':q,'pages':sorted(gold)})
            path.write_text(json.dumps(cases,indent=2))
        if not cases: return
        model = SentenceTransformer(MODEL)
        report = evaluate(c,pid,rows,cases,lambda q:model.encode([q],normalize_embeddings=True)[0].tolist())
        target = folder/datetime.now().strftime('results-%Y%m%d-%H%M%S-%f.json')
        target.write_text(json.dumps(report,indent=2))
        print(len(cases),'questions | page match within ranked chunks')
        for name,values in report['summary'].items():
            print(name,' '.join(f'{k}={v:.3f}' for k,v in values.items()))
        print('Saved',target)

if __name__=='__main__': main()
