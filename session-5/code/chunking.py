# Step 3 (deck slide 10): split documents into coherent, retrievable pieces.

def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks by character count.

    chunk_size: how many characters per chunk (300-800 is reasonable for runbooks).
    overlap:    characters shared between neighbours, so we don't cut mid-thought.
    """
    if overlap >= chunk_size:                      # guard: otherwise the loop can't move forward
        raise ValueError("overlap must be smaller than chunk_size")

    chunks: list[str] = []
    start = 0
    while start < len(text):                        # walk through the text in steps
        end = start + chunk_size                    # window end for this chunk
        chunks.append(text[start:end])              # slicing past the end is safe in Python
        start = end - overlap                       # step forward, minus the overlap
    return chunks
