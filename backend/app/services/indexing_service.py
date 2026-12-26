"""Service layer connecting the Codebase Indexer agent and search to persistence."""
import asyncio
from datetime import datetime, timezone

from app.agents.codebase_indexer.graph import run_codebase_indexer
from app.core.config import settings
from app.core.logging import get_logger
from app.models.repository import Repository
from app.rag.embeddings import get_embedder
from app.rag.store import search_index
from app.repositories.repository_repository import RepositoryRepository

logger = get_logger(__name__)


class IndexingService:
    def __init__(self, repository_repo: RepositoryRepository):
        self.repository_repo = repository_repo

    async def index(self, repository: Repository) -> Repository:
        """Build (or rebuild) the search index, inline within the request.

        A failed rebuild leaves the previous index in place and searchable.
        """
        repository.index_status = "indexing"
        repository.index_error = None
        await self.repository_repo.commit()

        try:
            final_state = await run_codebase_indexer(
                repository_id=repository.id,
                repo_url=repository.url,
                branch=repository.default_branch,
                clone_dir=settings.REPO_CLONE_DIR,
            )
            error = final_state.get("error")
        except Exception as exc:  # noqa: BLE001
            logger.exception("Codebase indexer graph raised unexpectedly")
            final_state, error = {}, str(exc)

        if error:
            repository.index_status = "failed"
            repository.index_error = error
        else:
            repository.index_status = "ready"
            repository.indexed_at = datetime.now(timezone.utc)
            repository.chunk_count = final_state["chunk_count"]
            repository.embedding_model = final_state["embedding_model"]

        await self.repository_repo.commit()
        return repository

    async def search(self, repository: Repository, query: str, top_k: int) -> tuple[str, list[dict]]:
        """Return (embedding model name, matching chunks)."""
        embedder = get_embedder()
        vector = await asyncio.to_thread(embedder.embed_query, query)
        results = await asyncio.to_thread(
            search_index, repository.id, vector, embedder.name, top_k
        )
        return embedder.name, results
