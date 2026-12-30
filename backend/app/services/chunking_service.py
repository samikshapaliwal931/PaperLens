def chunk_pages(
    pages: list[dict],
    chunk_size: int = 150,
    overlap: int = 30
) -> list[dict]:

    if not 0 <= overlap < chunk_size:
        raise ValueError(
            "Overlap must be non-negative and smaller than chunk size"
        )

    chunks = []

    for page in pages:

        words = page["text"].split()

        start = 0

        while start < len(words):

            end = min(start + chunk_size, len(words))

            # Calculate potential next chunk size
            remaining = len(words) - end + overlap

            # Rebalance small trailing chunks
            if end < len(words) and remaining < chunk_size / 2:

                available_words = len(words) - start

                balanced_size = (
                    available_words + overlap + 1
                ) // 2

                end = start + balanced_size

            chunk_text = " ".join(words[start:end])

            chunks.append({
                "page_number": page["page_number"],
                "start": start,
                "end": end,
                "text": chunk_text
            })

            if end == len(words):
                break

            start = end - overlap

    return chunks