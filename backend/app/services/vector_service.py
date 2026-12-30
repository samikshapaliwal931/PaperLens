from pathlib import Path
import chromadb

from app.services.embedding_service import (
    generate_embeddings,
    generate_query_embedding
)


DB_PATH = Path(__file__).resolve().parents[2] / "chroma_db"

client = chromadb.PersistentClient(
    path=str(DB_PATH)
)

collection = client.get_or_create_collection(
    name="research_papers",
    metadata={"hnsw:space": "cosine"},
    embedding_function=None
)


def store_chunks(paper_id: str, chunks: list[dict]):

    texts = [chunk["text"] for chunk in chunks]

    embeddings = generate_embeddings(texts)

    ids = [
        f"{paper_id}_{i}"
        for i in range(len(chunks))
    ]

    metadata = [
        {
            "paper_id": paper_id,
            "page_number": chunk["page_number"],
            "chunk_index": i,
            "start": chunk["start"],
            "end": chunk["end"]
        }
        for i, chunk in enumerate(chunks)
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadata
    )

    # Remove stale chunks if a new index is shorter
    existing = collection.get(
        where={"paper_id": paper_id},
        include=[]
    )

    current_ids = set(ids)

    stale_ids = [
        item for item in existing["ids"]
        if item not in current_ids
    ]

    if stale_ids:
        collection.delete(ids=stale_ids)

    return len(ids)


def search_chunks(
    paper_id: str,
    query: str,
    top_k: int = 3
):

    existing = collection.get(
        where={"paper_id": paper_id},
        include=[]
    )

    if not existing["ids"]:
        return []

    query_embedding = generate_query_embedding(query)

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, len(existing["ids"])),
        where={"paper_id": paper_id},
        include=["documents", "metadatas", "distances"]
    )

    matches = []

    for i, text in enumerate(results["documents"][0]):

        metadata = results["metadatas"][0][i]

        matches.append({
            "page_number": metadata["page_number"],
            "chunk_index": metadata["chunk_index"],
            "similarity": round(
                1 - results["distances"][0][i], 4
            ),
            "text": text
        })

    return matches