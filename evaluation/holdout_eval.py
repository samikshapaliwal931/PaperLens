"""Fresh same-paper test. Supply the first results JSON to identify the paper."""
import os
os.environ["ANONYMIZED_TELEMETRY"] = "False"
import json, sys, tempfile, shutil
from datetime import datetime
from pathlib import Path
from paperlens_eval import SOURCE, MODEL, evaluate
from reranker_eval import RERANKER, compare

CASES = [
    ("Which four inputs are combined to recognise a sign?", [1,2,4,5,9,11,15,16]),
    ("What two tasks did the transformer approach by Camgoz and colleagues tackle together?", [3,17]),
    ("Which figure gives an overview of the proposed recognition pipeline?", [5]),
    ("What does the Greek letter sigma mean in the GRU equations?", [6]),
    ("Does the attention equation specify how many layers were implemented?", [7]),
    ("Who originally proposed ST-GCN for human action recognition?", [8,17]),
    ("Which processing stage is the main bottleneck before live recognition is feasible?", [9,14,15,16]),
    ("How much did top-five accuracy vary across runs, expressed as a standard deviation?", [1,10,16]),
    ("Which figure plots training behaviour for the skeleton-based network?", [13,14]),
    ("Did any funding agency provide a grant for the research?", [16]),
]

def main():
    import chromadb
    from sentence_transformers import SentenceTransformer, CrossEncoder
    src = Path(sys.argv[1])
    base = json.loads(src.read_text())
    pid = base["paper_id"]
    cases = [dict(question=q, pages=p) for q,p in CASES]
    if set(q for q,_ in CASES).intersection(x["question"] for x in base["questions"]):
        raise SystemExit("Repeated question in source run.")
    with tempfile.TemporaryDirectory() as tmp:
        db = shutil.copytree(SOURCE, Path(tmp)/"index", symlinks=True)
        if any(p.is_symlink() for p in db.rglob("*")):
            raise SystemExit("Index contains symlinks.")
        client = chromadb.PersistentClient(path=str(db))
        c = client.get_collection(name="research_papers", embedding_function=None)
        rows = c.get(where={"paper_id":pid}, include=["documents","metadatas"])
        if len(rows["ids"]) != base["chunks"] or {int(m["page_number"]) for m in rows["metadatas"]} != set(range(1,18)):
            raise SystemExit("Expected the same 17-page ISL index.")
        encoder = SentenceTransformer(MODEL)
        baseline = evaluate(c,pid,rows,cases,lambda q:encoder.encode([q],normalize_embeddings=True)[0].tolist())
        report = compare(baseline,c,encoder,CrossEncoder(RERANKER))
    target = src.with_name(datetime.now().strftime("holdout-%Y%m%d-%H%M%S-%f.json"))
    with target.open("x") as f:
        json.dump({"baseline":baseline,"reranking":report},f,indent=2,allow_nan=False)
    for name, metrics in {**baseline["summary"],**report["summary"]}.items():
        print(name, " ".join(f"{k}={v:.3f}" for k,v in metrics.items()))
    print("Hit@1 changes", report["hit1_changes"])
    print("Saved", target)

if __name__ == "__main__":
    main()
