"""Repository model: represents a codebase that has been cloned and analyzed."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Repository(Base):
    __tablename__ = "repositories"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False)
    local_path: Mapped[str] = mapped_column(String(1024), nullable=True)
    default_branch: Mapped[str] = mapped_column(String(255), nullable=True)

    status: Mapped[str] = mapped_column(
        String(32), default="pending"
    )  # pending | cloning | analyzing | ready | failed

    # JSON-serialized analysis summary produced by the Repository Analyzer agent.
    architecture_summary: Mapped[str] = mapped_column(Text, nullable=True)
    languages: Mapped[str] = mapped_column(Text, nullable=True)  # JSON: {"Python": 42.1, ...}
    dependency_graph: Mapped[str] = mapped_column(Text, nullable=True)  # JSON adjacency structure
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    # Search index built by the Codebase Indexer agent.
    index_status: Mapped[str] = mapped_column(
        String(32), default="not_indexed", server_default="not_indexed"
    )  # not_indexed | indexing | ready | failed
    indexed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    chunk_count: Mapped[int] = mapped_column(Integer, nullable=True)
    embedding_model: Mapped[str] = mapped_column(String(128), nullable=True)
    index_error: Mapped[str] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    owner: Mapped["User"] = relationship(back_populates="repositories")
    analysis_jobs: Mapped[list["AnalysisJob"]] = relationship(
        back_populates="repository", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Repository id={self.id} name={self.name} status={self.status}>"
