# PaperLens

**AI-powered research paper intelligence platform with citation-backed question answering.**

PaperLens helps users explore research papers through natural-language questions, semantic search and interactive PDF navigation. It uses Retrieval-Augmented Generation (RAG) to retrieve relevant passages and generate answers with page-level references.

The application runs locally without requiring paid LLM APIs.

## Dashboard Preview

![PaperLens Dashboard](docs/dashboard.png)

*Interactive PDF reader with AI-generated answers and clickable page-level citations.*

## Features

- PDF upload, validation and document storage
- Page-wise text extraction and preprocessing
- Overlapping text chunking
- Semantic search using vector embeddings
- AI-powered question answering
- Source quotation verification
- Clickable page-level citations
- Interactive PDF viewer with zoom and navigation
- Searchable research paper library
- Structured research summaries
- Local LLM inference through Ollama

## Tech Stack

| Component | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | Python, FastAPI |
| PDF Processing | PyMuPDF |
| Embeddings | Sentence Transformers, MiniLM |
| Vector Database | ChromaDB |
| Language Model | Qwen 2.5 3B |
| Model Runtime | Ollama |
| PDF Viewer | PDF.js |
| API Documentation | Swagger UI |

## System Architecture

```mermaid
flowchart TD
    A[PDF Upload] --> B[Text Extraction]
    B --> C[Text Cleaning]
    C --> D[Overlapping Chunks]
    D --> E[Embedding Generation]
    E --> F[(ChromaDB)]
    G[User Question] --> H[Semantic Search]
    F --> H
    H --> I[Retrieved Evidence]
    I --> J[Local LLM]
    J --> K[Quotation Verification]
    K --> L[Answer with Page Citations]
    F --> M[Rule-based Evidence Selection]
    M --> L
```

## How It Works

1. Users upload a research paper in PDF format.
2. The backend extracts and cleans text while preserving page numbers.
3. Text is divided into overlapping chunks.
4. Sentence Transformers generate 384-dimensional embeddings.
5. ChromaDB stores embeddings and document metadata.
6. Semantic search retrieves relevant passages for each question.
7. Ollama generates answers using the retrieved context.
8. Supporting quotations are checked against source passages.
9. Users can navigate directly to cited PDF pages.

Selected structured questions use rule-based evidence extraction.

## Getting Started

### Prerequisites

- Python 3.12
- Node.js 22.12 or later
- npm
- Ollama
- Git

### 1. Backend setup

From the project root, run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
```

### 2. Download the local language model

```bash
ollama pull qwen2.5:3b
```

Ensure Ollama is running.

### 3. Start the backend

```bash
python -m uvicorn app.main:app --reload --app-dir backend --port 8000
```

### 4. Start the frontend

Open a separate terminal from the project root.

```bash
cd frontend
npm ci
npm run dev
```

### 5. Open the application

- Dashboard — http://localhost:5173
- API documentation — http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/upload` | Upload a PDF |
| GET | `/library` | Retrieve research library |
| GET | `/library/{id}/pdf` | View stored PDF |
| GET | `/papers/{paper_id}/text` | Extract document text |
| GET | `/papers/{paper_id}/chunks` | Retrieve text chunks |
| POST | `/papers/{paper_id}/index` | Generate and store embeddings |
| POST | `/papers/{paper_id}/search` | Perform semantic search |
| POST | `/papers/{paper_id}/ask` | Ask questions with citations |

## Example Use Case

PaperLens was manually tested using a 17-page research manuscript on Indian Sign Language Recognition.

| Document Processing | Value |
|---|---|
| PDF pages | 17 |
| Generated chunks | 43 |
| Embedding dimensions | 384 |

**Example question**

What are the four input modalities used in the proposed architecture?

**Retrieved answer**

- Hand landmarks
- Pose landmarks
- Facial landmarks
- RGB video

Supporting citation — Page 1 of the uploaded manuscript.

## Current Limitations

- Answer quality depends on retrieval relevance and local model capabilities.
- Quotation matching does not guarantee complete factual correctness.
- Structured summaries use rule-based evidence selection.
- Broader evaluation across research domains is pending.

## Future Improvements

- Hybrid keyword and vector retrieval
- Multi-document comparison
- Automated RAG evaluation
- OCR support for scanned documents
- Docker-based deployment

## Author

**Samiksha Paliwal**

Computer Science and Engineering  
Symbiosis Institute of Technology, Nagpur

## Retrieval Evaluation

Evaluated four retrieval strategies across 40 manually
labelled questions from a 17-page research paper.

| Retrieval Method | Hit@1 | Hit@5 | MRR@5 |
|------------------|-------|-------|-------|
| TF-IDF | 70.0% | 90.0% | 0.782 |
| Semantic Search | 70.0% | 96.7% | 0.798 |
| Hybrid RRF | 66.7% | 100% | 0.797 |
| Hybrid + Cross-Encoder | 86.7% | 100% | 0.928 |

Results above are from the 30-question development set.

- Improved Hit@1 by 20 percentage points over hybrid retrieval.
- Corrected six first-ranked retrieval errors.
- Evaluated generalisation on 10 additional questions.
- Observed unchanged Hit@1 of 70% on the additional set.
- Investigated candidate retrieval and reranking failures.

[View detailed evaluation and failure analysis](evaluation/README.md)
