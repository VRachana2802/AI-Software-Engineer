import os
import shutil
import stat
from pathlib import Path

import pytest

from app.agents.repo_analyzer.nodes import (
    build_dependency_graph,
    clone_repository,
    cleanup_clone,
    detect_languages,
    summarize_architecture,
)

pytestmark = pytest.mark.asyncio


async def test_clone_repository_succeeds(sample_git_repo: str, tmp_path: Path):
    clone_dir = tmp_path / "clones"
    state = {"repo_url": sample_git_repo, "branch": None, "clone_dir": str(clone_dir)}

    result = await clone_repository(state)

    assert "error" not in result
    assert Path(result["local_path"]).exists()
    assert (Path(result["local_path"]) / "app" / "main.py").exists()
    assert result["resolved_branch"] == "main"

    shutil.rmtree(result["local_path"], ignore_errors=True)


async def test_clone_repository_reports_error_for_bad_url(tmp_path: Path):
    state = {
        "repo_url": "file:///nonexistent/path/that/does/not/exist",
        "branch": None,
        "clone_dir": str(tmp_path / "clones"),
    }
    result = await clone_repository(state)
    assert "error" in result
    assert "Failed to clone" in result["error"]


async def test_detect_languages_counts_files_correctly(sample_git_repo: str, tmp_path: Path):
    clone_state = await clone_repository(
        {"repo_url": sample_git_repo, "branch": None, "clone_dir": str(tmp_path / "clones")}
    )
    result = await detect_languages(clone_state)

    languages_by_name = {lang["language"]: lang for lang in result["languages"]}
    assert "Python" in languages_by_name
    assert "TypeScript" in languages_by_name
    assert "Markdown" in languages_by_name
    # __init__.py, main.py, services.py, utils.py = 4 python files
    assert languages_by_name["Python"]["file_count"] == 4
    assert result["total_files"] == languages_by_name["Python"]["file_count"] + sum(
        v["file_count"] for k, v in languages_by_name.items() if k != "Python"
    )

    shutil.rmtree(clone_state["local_path"], ignore_errors=True)


async def test_detect_languages_short_circuits_on_error():
    result = await detect_languages({"error": "clone failed"})
    assert result == {}


async def test_build_dependency_graph_finds_python_imports(sample_git_repo: str, tmp_path: Path):
    clone_state = await clone_repository(
        {"repo_url": sample_git_repo, "branch": None, "clone_dir": str(tmp_path / "clones")}
    )
    lang_state = await detect_languages(clone_state)
    merged_state = {**clone_state, **lang_state}

    result = await build_dependency_graph(merged_state)

    targets = {edge["target"] for edge in result["dependency_edges"]}
    assert "fastapi" in targets
    assert "sqlalchemy" in targets
    assert "FastAPI" in result["notable_frameworks"]
    assert "SQLAlchemy" in result["notable_frameworks"]
    assert "app" in result["top_level_modules"]
    assert "frontend" in result["top_level_modules"]

    shutil.rmtree(clone_state["local_path"], ignore_errors=True)


async def test_build_dependency_graph_short_circuits_on_error():
    result = await build_dependency_graph({"error": "clone failed"})
    assert result == {}


async def test_summarize_architecture_without_llm_key_uses_heuristic(monkeypatch):
    monkeypatch.setattr("app.core.config.settings.OPENAI_API_KEY", "")

    state = {
        "languages": [{"language": "Python", "file_count": 4, "percentage": 80.0}],
        "total_files": 5,
        "total_lines": 120,
        "top_level_modules": ["app", "frontend"],
        "notable_frameworks": ["FastAPI"],
    }
    result = await summarize_architecture(state)
    assert "Python" in result["overview"]
    assert "FastAPI" in result["overview"]


async def test_summarize_architecture_short_circuits_on_error():
    result = await summarize_architecture({"error": "clone failed"})
    assert result == {}


async def test_cleanup_clone_removes_directory(sample_git_repo: str, tmp_path: Path):
    clone_state = await clone_repository(
        {"repo_url": sample_git_repo, "branch": None, "clone_dir": str(tmp_path / "clones")}
    )
    assert Path(clone_state["local_path"]).exists()

    await cleanup_clone(clone_state)

    assert not Path(clone_state["local_path"]).exists()


async def test_cleanup_removes_read_only_files(tmp_path, monkeypatch):
    """Mimics Windows, where a read-only file cannot be deleted."""
    clone = tmp_path / "clone"
    clone.mkdir()
    locked = clone / "object"
    locked.write_text("x")
    locked.chmod(0o444)
    real_unlink = os.unlink

    def windows_like_unlink(path, *, dir_fd=None):
        if not os.stat(path, dir_fd=dir_fd).st_mode & stat.S_IWUSR:
            raise PermissionError(path)
        real_unlink(path, dir_fd=dir_fd)

    real_chmod = os.chmod
    # The handler may receive a bare file name, so chmod the known full path.
    monkeypatch.setattr(os, "unlink", windows_like_unlink)
    monkeypatch.setattr(os, "chmod", lambda path, mode: real_chmod(locked, 0o644))

    await cleanup_clone({"local_path": str(clone)})

    assert not clone.exists()
