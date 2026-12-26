"""Repository management and analysis endpoints."""
import json

from fastapi import APIRouter, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession
from app.rag.store import IndexNotFoundError
from app.repositories.repository_repository import AnalysisJobRepository, RepositoryRepository
from app.schemas.repository import (
    AnalysisJobResponse,
    ArchitectureSummary,
    IndexStatusResponse,
    PaginatedRepositories,
    RepositoryCreateRequest,
    RepositoryDetailResponse,
    RepositoryResponse,
    SearchRequest,
    SearchResponse,
)
from app.services.analysis_service import AnalysisService
from app.services.indexing_service import IndexingService

router = APIRouter(prefix="/repositories", tags=["repositories"])


@router.post("", response_model=RepositoryResponse, status_code=status.HTTP_201_CREATED)
async def create_repository(
    payload: RepositoryCreateRequest, current_user: CurrentUser, db: DbSession
) -> RepositoryResponse:
    service = AnalysisService(RepositoryRepository(db), AnalysisJobRepository(db))
    repo = await service.create_repository(
        owner_id=current_user.id,
        url=str(payload.url),
        name=payload.name,
        branch=payload.branch,
    )
    return RepositoryResponse.model_validate(repo)


@router.get("", response_model=PaginatedRepositories)
async def list_repositories(
    current_user: CurrentUser,
    db: DbSession,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> PaginatedRepositories:
    repo_repository = RepositoryRepository(db)
    offset = (page - 1) * page_size
    items = await repo_repository.list_for_owner(current_user.id, offset=offset, limit=page_size)
    total = await repo_repository.count_for_owner(current_user.id)
    return PaginatedRepositories(
        items=[RepositoryResponse.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
    )


async def _get_owned_repository(repository_id: str, current_user, db):
    repo_repository = RepositoryRepository(db)
    repo = await repo_repository.get(repository_id)
    if repo is None or repo.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found")
    return repo, repo_repository


@router.get("/{repository_id}", response_model=RepositoryDetailResponse)
async def get_repository(repository_id: str, current_user: CurrentUser, db: DbSession) -> RepositoryDetailResponse:
    repo, _ = await _get_owned_repository(repository_id, current_user, db)

    architecture_summary = None
    if repo.architecture_summary:
        architecture_summary = ArchitectureSummary.model_validate(json.loads(repo.architecture_summary))

    # repo.architecture_summary is a raw JSON string on the ORM model, which
    # collides with the schema's typed ArchitectureSummary field, so build
    # the base fields first and attach the parsed summary separately.
    base = RepositoryResponse.model_validate(repo)
    return RepositoryDetailResponse(**base.model_dump(), architecture_summary=architecture_summary)


@router.post("/{repository_id}/analyze", response_model=AnalysisJobResponse, status_code=status.HTTP_202_ACCEPTED)
async def analyze_repository(repository_id: str, current_user: CurrentUser, db: DbSession) -> AnalysisJobResponse:
    """Run the Repository Analyzer agent against this repository.

    Runs inline (synchronously within the request) in phase 1. A production
    deployment would enqueue this onto a Celery worker and return
    immediately with status=queued; the response shape (AnalysisJobResponse)
    is already designed for that so the frontend doesn't need to change
    when that lands.
    """
    repo, repo_repository = await _get_owned_repository(repository_id, current_user, db)

    service = AnalysisService(repo_repository, AnalysisJobRepository(db))
    job = await service.run_analysis(repo)
    return AnalysisJobResponse.model_validate(job)


@router.get("/{repository_id}/jobs", response_model=list[AnalysisJobResponse])
async def list_analysis_jobs(repository_id: str, current_user: CurrentUser, db: DbSession) -> list[AnalysisJobResponse]:
    _, _ = await _get_owned_repository(repository_id, current_user, db)
    job_repo = AnalysisJobRepository(db)
    jobs = await job_repo.list_for_repository(repository_id)
    return [AnalysisJobResponse.model_validate(j) for j in jobs]


@router.post("/{repository_id}/index", response_model=IndexStatusResponse, status_code=status.HTTP_202_ACCEPTED)
async def index_repository(repository_id: str, current_user: CurrentUser, db: DbSession) -> IndexStatusResponse:
    """Run the Codebase Indexer agent (inline for now, like /analyze)."""
    repo, repo_repository = await _get_owned_repository(repository_id, current_user, db)
    repo = await IndexingService(repo_repository).index(repo)
    return IndexStatusResponse.model_validate(repo)


@router.get("/{repository_id}/index", response_model=IndexStatusResponse)
async def get_index_status(repository_id: str, current_user: CurrentUser, db: DbSession) -> IndexStatusResponse:
    repo, _ = await _get_owned_repository(repository_id, current_user, db)
    return IndexStatusResponse.model_validate(repo)


@router.post("/{repository_id}/search", response_model=SearchResponse)
async def search_repository(
    repository_id: str, payload: SearchRequest, current_user: CurrentUser, db: DbSession
) -> SearchResponse:
    repo, repo_repository = await _get_owned_repository(repository_id, current_user, db)
    if repo.indexed_at is None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Repository has not been indexed yet")

    try:
        model, results = await IndexingService(repo_repository).search(repo, payload.query, payload.top_k)
    except IndexNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return SearchResponse(embedding_model=model, results=results)
