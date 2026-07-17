from pathlib import Path

import pytest

from app.agents.repo_analyzer.graph import run_repo_analyzer

pytestmark = pytest.mark.asyncio


async def test_full_graph_runs_end_to_end(sample_git_repo: str, tmp_path: Path):
    final_state = await run_repo_analyzer(
        repo_url=sample_git_repo, branch=None, clone_dir=str(tmp_path / "clones")
    )

    assert final_state.get("error") is None
    assert final_state["total_files"] > 0
    assert any(lang["language"] == "Python" for lang in final_state["languages"])
    assert "FastAPI" in final_state["notable_frameworks"]
    assert final_state["overview"]
    # cleanup_clone should have removed the working directory by the end of the graph
    assert not Path(final_state["local_path"]).exists()


async def test_full_graph_propagates_clone_failure(tmp_path: Path):
    final_state = await run_repo_analyzer(
        repo_url="file:///this/path/does/not/exist",
        branch=None,
        clone_dir=str(tmp_path / "clones"),
    )
    assert final_state.get("error") is not None
    # downstream nodes should not have populated data
    assert "languages" not in final_state or final_state.get("languages") == []
