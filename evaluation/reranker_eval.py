"""Compare hybrid retrieval with a cross-encoder on an existing PaperLens run."""
import json
import os
import shutil
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean
from time import perf_counter

from sklearn.feature_extraction.text import TfidfVectorizer
from paperlens_eval import SOURCE, MODEL, score

RERANKER = "cross-encoder/ms-marco-MiniLM-L-6-v2"
METRICS = ("Hit@1", "Hit@5", "MRR@5")


def compare(base, collection, encoder, reranker):
    pid = base["paper_id"]
    rows = collection.get(where={"paper_id": pid}, include=["documents", "metadatas"])
    docs = dict(zip(rows["ids"], rows["documents"]))
    pages = {key: int(m["page_number"]) for key, m in zip(rows["ids"], rows["metadatas"])}
    keys = sorted(docs)
    if len(keys) != base["chunks"] or len(keys) < 5:
        raise SystemExit("Index size differs from the saved run or has fewer than five chunks.")
    tf = TfidfVectorizer()
    matrix = tf.fit_transform([docs[k] for k in keys])
    cases = base["questions"]
    details = []
    for n, case in enumerate(cases, 1):
        q = case["question"]
        weights = (matrix @ tf.transform([q]).T).toarray().ravel()
        lexical = [keys[i] for i in weights.argsort(kind="stable")[::-1] if weights[i] > 0][:20]
        vector = encoder.encode([q], normalize_embeddings=True)[0].tolist()
        semantic = collection.query(query_embeddings=[vector], where={"paper_id": pid},
                                    n_results=min(20, len(keys)), include=["distances"])["ids"][0]
        fused = defaultdict(float)
        for ranking in (semantic, lexical):
            for i, key in enumerate(ranking, 1):
                fused[key] += 1 / (60 + i)
        top = sorted(fused, key=fused.get, reverse=True)[:5]
        if [pages[k] for k in top] != case["results"]["Hybrid"]["top_pages"]:
            raise SystemExit(f"Q{n}: hybrid page order differs from saved run. Check paper/index and model.")
        details.append({"number": n, "question": q, "pages": case["pages"], "candidates": top})

    print(f"Hybrid page sequences matched for all {len(details)} questions.")
    for item in details:
        top = item["candidates"]
        pairs = [(item["question"], docs[k]) for k in top]
        start = perf_counter()
        values = reranker.predict(pairs, batch_size=5, show_progress_bar=False)
        item["rerank_ms"] = 1000 * (perf_counter() - start)
        item["cross_scores"] = dict(zip(top, map(float, values), strict=True))
        order = sorted(top, key=item["cross_scores"].get, reverse=True)
        item["reranked_ids"] = order
        item["results"] = {
            name: {"top_pages": [pages[k] for k in rank],
                   "scores": score(rank, pages, set(item["pages"]))}
            for name, rank in [("Hybrid", top), ("Reranked", order)]
        }
    summary = {}
    for method in ("Hybrid", "Reranked"):
        scores = [item["results"][method]["scores"] for item in details]
        summary[method] = dict(zip(METRICS, map(mean, zip(*scores))))
    flips = {}
    for label, change in (("Gained", 1), ("Lost", -1)):
        flips[label] = [d["number"] for d in details if
            d["results"]["Reranked"]["scores"][0] - d["results"]["Hybrid"]["scores"][0] == change]
    return {"paper_id": pid, "model": MODEL, "reranker": RERANKER, "summary": summary,
            "hit1_changes": flips, "questions": details}


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Pass the original results-*.json file as the only argument.")
    source = Path(sys.argv[1])
    base = json.loads(source.read_text())
    if base["model"] != MODEL or not base["questions"]:
        raise SystemExit("Check the embedding model and saved question list.")
    if not (SOURCE / "chroma.sqlite3").is_file():
        raise SystemExit(f"No Chroma index found at {SOURCE}")
    os.environ["ANONYMIZED_TELEMETRY"] = "False"
    import chromadb
    from sentence_transformers import SentenceTransformer, CrossEncoder
    with tempfile.TemporaryDirectory() as tmp:
        copy = shutil.copytree(SOURCE, Path(tmp) / "index", symlinks=True)
        if any(p.is_symlink() for p in copy.rglob("*")):
            raise SystemExit("Index contains symbolic links. Stopping.")
        client = chromadb.PersistentClient(path=str(copy))
        collection = client.get_collection(name="research_papers", embedding_function=None)
        report = compare(base, collection, SentenceTransformer(MODEL), CrossEncoder(RERANKER))
    report["baseline_file"] = source.name
    target = source.with_name(datetime.now().strftime("reranker-%Y%m%d-%H%M%S-%f.json"))
    with target.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    for method, metrics in report["summary"].items():
        print(method, " ".join(f"{k}={v:.3f}" for k, v in metrics.items()))
    print("Hit@1 question changes:", report["hit1_changes"])
    print("Saved", target)


if __name__ == "__main__":
    main()
