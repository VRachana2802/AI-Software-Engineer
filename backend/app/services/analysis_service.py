"""Service layer connecting the Repository Analyzer LangGraph agent to persistence."""
import json
from datetime import datetime, timezone

from app.agents.repo_analyzer.graph import run_repo_analyzer
from app.core.config import settings
from app.core.logging import get_logger
from app.models.analysis_job import AnalysisJob
from app.models.repository import Repository
from app.repositories.repository_repository import AnalysisJobRepository, RepositoryRepository

logger = get_logger(__name__)


class AnalysisService:
    def __init__(
        self,
        repository_repo: RepositoryRepository,
        analysis_job_repo: AnalysisJobRepository,
    ):
        self.repository_repo = repository_repo
        self.analysis_job_repo = analysis_job_repo

    async def create_repository(self, owner_id: str, url: str, name: str | None, branch: str | None) -> Repository:
        display_name = name or url.rstrip("/").split("/")[-1].removesuffix(".git")
        repo = Repository(
            owner_id=owner_id,
            name=display_name,
            url=url,
            default_branch=branch,  # left null unless user specified; resolved on first analysis
            status="pending",
        )
        repo = await self.repository_repo.add(repo)
        await self.repository_repo.commit()
        return repo

    async def run_analysis(self, repository: Repository) -> AnalysisJob:
        """Run the Repository Analyzer graph synchronously and persist the result.

        In production this would be dispatched to a Celery worker (see
        app.workers.tasks); it's invoked inline here so phase 1 is runnable
        end-to-end without standing up Redis/Celery first.
        """
        job = AnalysisJob(repository_id=repository.id, status="running", current_step="clone_repository")
        job = await self.analysis_job_repo.add(job)
        repository.status = "analyzing"
        await self.analysis_job_repo.commit()

        try:
            final_state = await run_repo_analyzer(
                repo_url=repository.url,
                branch=repository.default_branch,
                clone_dir=settings.REPO_CLONE_DIR,
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Repository analyzer graph raised unexpectedly")
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.error_message = str(exc)
            repository.status = "failed"
            repository.error_message = str(exc)
            await self.analysis_job_repo.commit()
            return job

        if final_state.get("error"):
            job.status = "failed"
            job.completed_at = datetime.now(timezone.utc)
            job.error_message = final_state["error"]
            repository.status = "failed"
            repository.error_message = final_state["error"]
            await self.analysis_job_repo.commit()
            return job

        architecture_summary = {
            "overview": final_state.get("overview", ""),
            "total_files": final_state.get("total_files", 0),
            "total_lines": final_state.get("total_lines", 0),
            "languages": final_state.get("languages", []),
            "top_level_modules": final_state.get("top_level_modules", []),
            "dependency_edges": final_state.get("dependency_edges", []),
            "notable_frameworks": final_state.get("notable_frameworks", []),
        }

        repository.status = "ready"
        repository.default_branch = final_state.get("resolved_branch", repository.default_branch)
        repository.architecture_summary = json.dumps(architecture_summary)
        repository.languages = json.dumps(final_state.get("languages", []))
        repository.dependency_graph = json.dumps(final_state.get("dependency_edges", []))
        repository.error_message = None

        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        job.current_step = "done"
        job.result_json = json.dumps(architecture_summary)

        await self.analysis_job_repo.commit()
        return job
