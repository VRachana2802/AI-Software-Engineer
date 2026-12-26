"""Pydantic schemas for repository and analysis endpoints."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator

_VALID_SCHEMES = ("https://", "http://", "git://", "ssh://", "file://", "git@")


class RepositoryCreateRequest(BaseModel):
    url: str = Field(
        min_length=1,
        max_length=1024,
        description="Git clone URL (https://, ssh://, git://, git@host:, or file:// for local repos)",
    )
    name: str | None = Field(default=None, description="Display name; defaults to repo slug")
    branch: str | None = Field(default=None, description="Branch to clone; defaults to repo's default")

    @field_validator("url")
    @classmethod
    def validate_git_url(cls, v: str) -> str:
        if not v.startswith(_VALID_SCHEMES):
            raise ValueError(
                "url must be a valid git clone URL (https://, ssh://, git://, git@host:, or file://)"
            )
        return v


class RepositoryResponse(BaseModel):
    id: str
    name: str
    url: str
    default_branch: str | None
    status: str
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LanguageBreakdown(BaseModel):
    language: str
    file_count: int
    percentage: float


class DependencyEdge(BaseModel):
    source: str
    target: str
    kind: str  # "import" | "requires" | "internal"


class ArchitectureSummary(BaseModel):
    overview: str
    total_files: int
    total_lines: int
    languages: list[LanguageBreakdown]
    top_level_modules: list[str]
    dependency_edges: list[DependencyEdge]
    notable_frameworks: list[str] = Field(default_factory=list)


class RepositoryDetailResponse(RepositoryResponse):
    architecture_summary: ArchitectureSummary | None = None


class AnalysisJobResponse(BaseModel):
    id: str
    repository_id: str
    status: str
    current_step: str | None
    error_message: str | None
    started_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class PaginatedRepositories(BaseModel):
    items: list[RepositoryResponse]
    total: int
    page: int
    page_size: int


class IndexStatusResponse(BaseModel):
    index_status: str
    indexed_at: datetime | None
    chunk_count: int | None
    embedding_model: str | None
    index_error: str | None

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=50)

    @field_validator("query")
    @classmethod
    def query_not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("query must not be blank")
        return v.strip()


class SearchResult(BaseModel):
    path: str
    language: str
    start_line: int
    end_line: int
    kind: str
    symbol: str | None
    content: str
    score: float


class SearchResponse(BaseModel):
    embedding_model: str
    results: list[SearchResult]
