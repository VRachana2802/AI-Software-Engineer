"""Data access for Repository and AnalysisJob entities.

Named RepositoryRepository (the "Repository pattern" applied to the
"Repository" domain entity) -- yes, it reads a little tongue-in-cheek,
but it's the clearest name for what it is.
"""
from sqlalchemy import select

from app.models.analysis_job import AnalysisJob
from app.models.repository import Repository
from app.repositories.base import BaseRepository


class RepositoryRepository(BaseRepository[Repository]):
    model = Repository

    async def list_for_owner(self, owner_id: str, offset: int = 0, limit: int = 20) -> list[Repository]:
        stmt = (
            select(Repository)
            .where(Repository.owner_id == owner_id)
            .order_by(Repository.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def count_for_owner(self, owner_id: str) -> int:
        from sqlalchemy import func

        stmt = select(func.count()).select_from(Repository).where(Repository.owner_id == owner_id)
        result = await self.session.execute(stmt)
        return int(result.scalar_one())


class AnalysisJobRepository(BaseRepository[AnalysisJob]):
    model = AnalysisJob

    async def list_for_repository(self, repository_id: str) -> list[AnalysisJob]:
        stmt = (
            select(AnalysisJob)
            .where(AnalysisJob.repository_id == repository_id)
            .order_by(AnalysisJob.started_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
