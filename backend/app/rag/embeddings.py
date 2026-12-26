"""
Embedding backends.

With OPENAI_API_KEY set, chunks are embedded with an OpenAI embedding model
(true semantic search). Without it, a deterministic local embedder is used so
the pipeline runs offline and in CI. The local one matches on shared words and
identifier parts only -- it does not understand synonyms or meaning.
"""
import hashlib
import math
import re
from collections import Counter
from typing import Protocol

import numpy as np

from app.core.config import settings

LOCAL_MODEL_NAME = "local-hashing-v1"


class Embedder(Protocol):
    name: str

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...

    def embed_query(self, text: str) -> np.ndarray: ...


def _normalize(vectors: np.ndarray) -> np.ndarray:
    """L2-normalize rows so inner product equals cosine similarity."""
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (vectors / norms).astype("float32")


_WORD_RE = re.compile(r"[A-Za-z]+|\d+")
_CAMEL_RE = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")
_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "from", "how",
    "in", "is", "it", "of", "on", "or", "the", "this", "to", "we", "what", "where", "with",
    "def", "self", "return", "import", "const", "let", "var",
}


def _tokenize(text: str) -> list[str]:
    """Split text into lowercase words, breaking camelCase and snake_case apart."""
    tokens: list[str] = []
    for word in _WORD_RE.findall(text):
        for part in _CAMEL_RE.findall(word):
            token = part.lower()
            if token in _STOPWORDS:
                continue
            # Crude plural folding so "passwords" matches "password".
            if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
                token = token[:-1]
            tokens.append(token)
    return tokens


class HashingEmbedder:
    name = LOCAL_MODEL_NAME
    dimensions = 2048

    def _embed(self, text: str) -> np.ndarray:
        vector = np.zeros(self.dimensions, dtype="float32")
        for token, count in Counter(_tokenize(text)).items():
            digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0 + math.log(count)
        return vector

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self.dimensions), dtype="float32")
        return _normalize(np.stack([self._embed(t) for t in texts]))

    def embed_query(self, text: str) -> np.ndarray:
        return self.embed_documents([text])[0]


class OpenAIEmbedder:
    def __init__(self, api_key: str, model: str):
        from langchain_openai import OpenAIEmbeddings

        self.name = model
        # chunk_size bounds each request: 40 * MAX_CHUNK_CHARS stays within API limits.
        # check_embedding_ctx_length=False because the chunker already caps input size.
        self._client = OpenAIEmbeddings(
            model=model, api_key=api_key, chunk_size=40, check_embedding_ctx_length=False
        )

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return _normalize(np.array(self._client.embed_documents(texts), dtype="float32"))

    def embed_query(self, text: str) -> np.ndarray:
        return _normalize(np.array([self._client.embed_query(text)], dtype="float32"))[0]


def get_embedder() -> Embedder:
    if settings.OPENAI_API_KEY:
        return OpenAIEmbedder(settings.OPENAI_API_KEY, settings.EMBEDDING_MODEL)
    return HashingEmbedder()
