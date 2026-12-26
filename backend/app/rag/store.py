"""
FAISS index persistence, one file per repository.

The vectors and their chunk metadata live in a single zip archive that is
swapped into place atomically, so a reader never sees a half-written index or
vectors that don't match the metadata. Nothing is pickled.
"""
import json
import os
import tempfile
import zipfile
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings
from app.rag.chunker import CodeChunk


class IndexNotFoundError(Exception):
    pass


def _index_path(repository_id: str) -> Path:
    return Path(settings.INDEX_DIR) / f"{repository_id}.zip"


def save_index(repository_id: str, chunks: list[CodeChunk], vectors: np.ndarray, model: str) -> None:
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)

    path = _index_path(repository_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    os.close(handle)
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("index.faiss", faiss.serialize_index(index).tobytes())
            archive.writestr(
                "chunks.json",
                json.dumps({"model": model, "chunks": [c.to_dict() for c in chunks]}),
            )
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def search_index(repository_id: str, query: np.ndarray, model: str, top_k: int) -> list[dict]:
    """Return up to `top_k` chunks (with a cosine `score`), best first."""
    path = _index_path(repository_id)
    if not path.exists():
        raise IndexNotFoundError("Index file is missing; index the repository again")

    with zipfile.ZipFile(path) as archive:
        metadata = json.loads(archive.read("chunks.json"))
        raw = np.frombuffer(archive.read("index.faiss"), dtype="uint8")

    if metadata["model"] != model:
        raise IndexNotFoundError(
            f"Index was built with '{metadata['model']}' but the current embedding model is "
            f"'{model}'; index the repository again"
        )

    index = faiss.deserialize_index(raw.copy())
    scores, ids = index.search(query.reshape(1, -1), min(top_k, index.ntotal))
    return [
        {**metadata["chunks"][i], "score": round(float(score), 4)}
        for score, i in zip(scores[0], ids[0])
        if i >= 0 and score > 0
    ]
