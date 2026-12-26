"""Typed state passed between LangGraph nodes for the Repository Analyzer graph."""
from typing import TypedDict


class LanguageStat(TypedDict):
    language: str
    file_count: int
    percentage: float


class DependencyEdge(TypedDict):
    source: str
    target: str
    kind: str


class RepoAnalyzerState(TypedDict, total=False):
    # --- inputs ---
    repo_url: str
    branch: str | None
    clone_dir: str

    # --- populated by clone_repository node ---
    local_path: str
    resolved_branch: str

    # --- populated by detect_languages node ---
    languages: list[LanguageStat]
    total_files: int
    total_lines: int

    # --- populated by build_dependency_graph node ---
    dependency_edges: list[DependencyEdge]
    top_level_modules: list[str]
    notable_frameworks: list[str]

    # --- populated by summarize_architecture node ---
    overview: str

    # --- error propagation ---
    error: str | None


class CodebaseIndexerState(TypedDict, total=False):
    """State for the Codebase Indexer graph."""

    # --- inputs ---
    repository_id: str
    repo_url: str
    branch: str | None
    clone_dir: str

    # --- populated by clone_repository node ---
    local_path: str
    resolved_branch: str

    # --- populated by chunk_code node ---
    chunks: list

    # --- populated by embed_and_store node ---
    chunk_count: int
    embedding_model: str

    # --- error propagation ---
    error: str | None


class AssistantState(TypedDict, total=False):
    """State for the assistant graph."""

    # --- inputs ---
    repository_id: str
    message: str
    task: str | None
    diff: str | None
    history: list  # [{"role": ..., "content": ...}], oldest first

    # --- populated by the nodes ---
    context: list
    answer: str
