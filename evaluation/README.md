## Retrieval evaluation

Can PaperLens put a supporting page first? I tested 40 questions on one 17-page Indian Sign Language recognition paper. I used 30 questions for development and wrote 10 more after reviewing the first results. The second set tests new questions on the same document.

| Set | Method | Hit@1 | Hit@5 | MRR@5 |
|---|---|---:|---:|---:|
| Development | TF-IDF | 21/30 | 27/30 | 0.782 |
| Development | Chroma | 21/30 | 29/30 | 0.798 |
| Development | Hybrid | 20/30 | 30/30 | 0.797 |
| Development | Hybrid + reranking | 26/30 | 30/30 | 0.928 |
| New questions | TF-IDF | 7/10 | 9/10 | 0.800 |
| New questions | Chroma | 7/10 | 9/10 | 0.783 |
| New questions | Hybrid | 7/10 | 9/10 | 0.800 |
| New questions | Hybrid + reranking | 7/10 | 9/10 | 0.800 |

### What changed

I combined up to 20 positive TF-IDF matches and 20 Chroma matches (all-MiniLM-L6-v2) using reciprocal rank fusion with k = 60. I then used cross-encoder/ms-marco-MiniLM-L-6-v2 to reorder the top five chunks. These experiments run separately from the app.

A hit means a retrieved chunk comes from a labelled supporting PDF page. Multiple chunks can come from the same page. MRR@5 averages the reciprocal rank of the first hit, with zero for a miss. Page matches alone cannot establish that the chunk contains the answer or that the LLM answered correctly.

### Where it failed

Reranking corrected six first results on the development set and displaced none. On new questions it corrected two and displaced two. For the top-five accuracy variation and skeleton training figure questions, the first supporting page fell from rank one to two. For the pipeline overview figure, page 5 never made the candidate list. Reordering those five chunks could not recover it, and Hit@5 is fixed by design.

I kept reranking experimental. Next I would test a wider candidate pool for figure queries, measure latency, and validate on other papers before changing the default.

### Run locally

Use the PaperLens Python environment with ChromaDB, scikit-learn and sentence-transformers installed. Index the same paginated PDF first. Stop backend writes before running the scripts, which copy the local Chroma index to a temporary directory. The first run may download model weights.

1. Run `python evaluation/paperlens_eval.py` from the repository root. Select the paper. For a fresh question set, paste the alternating questions and page labels from [ISL_30.txt](ISL_30.txt) at the question prompt. Submit an empty question to run. If the 30 questions are already saved, submit an empty question directly.
2. Run `python evaluation/reranker_eval.py PATH_TO_RESULTS_JSON` using the first script's results file.
3. Run `python evaluation/holdout_eval.py PATH_TO_RESULTS_JSON` with that same original file. The ten extra questions are embedded in the script.

The source PDF and local result files are excluded from this benchmark package. Page labels depend on the original PDF layout.
