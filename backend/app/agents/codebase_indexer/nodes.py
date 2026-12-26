"""
Nodes for the Codebase Indexer LangGraph.

Cloning and cleanup are shared with the Repository Analyzer. Every node here
reports failures through state["error"] so cleanup always gets to run.
CPU- and network-bound work runs in a thread to keep the event loop free.
"""
import asyncio
from pathlib import Path

from app.agents.repo_analyzer.nodes import EXTENSION_LANGUAGE_MAP, _iter_source_files
from app.agents.state import CodebaseIndexerState
from app.core.config import settings
from app.core.logging import get_logger
from app.rag.chunker import CodeChunk, chunk_source
from app.rag.embeddings import get_embedder
from app.rag.store import save_index

logger = get_logger(__name__)

# Machine-generated files that would only add noise to search results.
_SKIPPED_FILES = {
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "composer.lock", "Cargo.lock",
}


def _collect_chunks(root: Path) -> list[CodeChunk]:
    chunks: list[CodeChunk] = []
    for file_path in sorted(_iter_source_files(root)):
        ext = file_path.suffix.lower()
        language = EXTENSION_LANGUAGE_MAP.get(ext)
        if language is None or file_path.name in _SKIPPED_FILES:
            continue
        # Never follow symlinks: an untrusted repo could point one at a file on
        # this server, and search would then hand its contents back to the user.
        if file_path.is_symlink() or not file_path.is_file():
            continue
        if file_path.stat().st_size > settings.MAX_INDEX_FILE_KB * 1024:
            continue

        source = file_path.read_text(encoding="utf-8", errors="ignore")
        rel = file_path.relative_to(root).as_posix()
        chunks.extend(chunk_source(rel, ext, language, source))

        if len(chunks) > settings.MAX_INDEX_CHUNKS:
            raise ValueError(
                f"Repository is too large to index (more than {settings.MAX_INDEX_CHUNKS} chunks)"
            )
    return chunks


async def chunk_code(state: CodebaseIndexerState) -> dict:
    if state.get("error"):
        return {}
    try:
        chunks = await asyncio.to_thread(_collect_chunks, Path(state["local_path"]))
    except Exception as exc:  # noqa: BLE001
        logger.exception("Chunking failed")
        return {"error": f"Failed to chunk repository: {exc}"}
    if not chunks:
        return {"error": "No indexable source files found in this repository"}
    return {"chunks": chunks}


async def embed_and_store(state: CodebaseIndexerState) -> dict:
    if state.get("error"):
        return {}

    chunks = state["chunks"]
    # The path and symbol carry a lot of meaning, so they are embedded with the code.
    texts = [f"{c.path} {c.symbol or ''}\n{c.content}" for c in chunks]
    try:
        embedder = get_embedder()
        vectors = await asyncio.to_thread(embedder.embed_documents, texts)
        await asyncio.to_thread(
            save_index, state["repository_id"], chunks, vectors, embedder.name
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Embedding failed")
        return {"error": f"Failed to build the search index: {exc}"}

    return {"chunk_count": len(chunks), "embedding_model": embedder.name}
