from sentence_transformers import SentenceTransformer
from functools import lru_cache


@lru_cache(maxsize=1)
def get_model():

    return SentenceTransformer(
        "sentence-transformers/all-MiniLM-L6-v2"
    )


def generate_embeddings(texts: list[str]) -> list[list[float]]:

    model = get_model()

    embeddings = model.encode(
        texts,
        normalize_embeddings=True
    )

    return embeddings.tolist()


def generate_query_embedding(query: str) -> list[float]:

    return generate_embeddings([query])[0]