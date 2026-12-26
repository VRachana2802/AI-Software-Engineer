import os
from pathlib import Path

import git
import pytest
from httpx import AsyncClient

from app.agents.codebase_indexer.graph import run_codebase_indexer
from app.core.config import settings
from app.rag import embeddings
from app.rag.store import IndexNotFoundError, search_index


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """Keep indexes in a temp dir and never call OpenAI, even if .env has a key."""
    monkeypatch.setattr(settings, "INDEX_DIR", str(tmp_path / "indexes"))
    monkeypatch.setattr(settings, "REPO_CLONE_DIR", str(tmp_path / "clones"))
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")


def _search(repository_id: str, query: str, top_k: int = 5) -> list[dict]:
    embedder = embeddings.get_embedder()
    return search_index(repository_id, embedder.embed_query(query), embedder.name, top_k)


async def test_graph_indexes_searches_and_cleans_up(sample_git_repo: str):
    state = await run_codebase_indexer("repo-1", sample_git_repo, None, settings.REPO_CLONE_DIR)

    assert state.get("error") is None
    assert state["chunk_count"] > 0
    assert not Path(state["local_path"]).exists()
    assert _search("repo-1", "FastAPI app")[0]["path"] == "app/main.py"
    assert _search("repo-1", "zzzqqq") == []


async def test_symlinks_are_never_indexed(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOPSECRET password\n")
    repo_dir = tmp_path / "evil"
    repo = git.Repo.init(repo_dir, initial_branch="main")
    repo.config_writer().set_value("user", "name", "T").release()
    repo.config_writer().set_value("user", "email", "t@example.com").release()
    (repo_dir / "ok.py").write_text("def ok():\n    pass\n")
    try:
        os.symlink(secret, repo_dir / "leak.py")
    except OSError:
        pytest.skip("This system does not allow creating symlinks")
    repo.git.add("-A")
    repo.index.commit("init")

    state = await run_codebase_indexer("evil", f"file://{repo_dir}", None, settings.REPO_CLONE_DIR)

    assert state.get("error") is None
    assert _search("evil", "TOPSECRET password") == []


async def test_chunk_limit_reports_error_and_cleans_up(sample_git_repo: str, monkeypatch):
    monkeypatch.setattr(settings, "MAX_INDEX_CHUNKS", 1)

    state = await run_codebase_indexer("big", sample_git_repo, None, settings.REPO_CLONE_DIR)

    assert "too large" in state["error"]
    assert not Path(state["local_path"]).exists()
    with pytest.raises(IndexNotFoundError):
        _search("big", "anything")


async def test_index_from_another_model_is_rejected(sample_git_repo: str):
    await run_codebase_indexer("repo-2", sample_git_repo, None, settings.REPO_CLONE_DIR)
    query = embeddings.HashingEmbedder().embed_query("app")

    with pytest.raises(IndexNotFoundError, match="index the repository again"):
        search_index("repo-2", query, "text-embedding-3-small", 5)


def test_openai_embedder_is_used_when_key_is_set(monkeypatch):
    class FakeClient:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

        def embed_documents(self, texts):
            return [[3.0, 4.0] for _ in texts]

    monkeypatch.setattr("langchain_openai.OpenAIEmbeddings", FakeClient)
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "sk-test")

    embedder = embeddings.get_embedder()

    assert embedder.name == settings.EMBEDDING_MODEL
    assert embedder.embed_documents(["a"]).tolist() == [pytest.approx([0.6, 0.8])]


async def _create(client: AsyncClient, headers: dict, url: str) -> str:
    response = await client.post("/api/repositories", json={"url": url}, headers=headers)
    return response.json()["id"]


async def test_index_and_search_over_http(client: AsyncClient, auth_headers: dict, sample_git_repo: str):
    repo_id = await _create(client, auth_headers, sample_git_repo)
    base = f"/api/repositories/{repo_id}"

    before = await client.post(f"{base}/search", json={"query": "app"}, headers=auth_headers)
    assert before.status_code == 409

    indexed = await client.post(f"{base}/index", headers=auth_headers)
    assert indexed.status_code == 202
    assert indexed.json()["index_status"] == "ready"
    assert indexed.json()["chunk_count"] > 0

    found = await client.post(f"{base}/search", json={"query": "sqlalchemy", "top_k": 2}, headers=auth_headers)
    assert found.status_code == 200
    assert found.json()["embedding_model"] == "local-hashing-v1"
    assert 1 <= len(found.json()["results"]) <= 2

    blank = await client.post(f"{base}/search", json={"query": "   "}, headers=auth_headers)
    assert blank.status_code == 422


async def test_failed_reindex_keeps_previous_index(
    client: AsyncClient, auth_headers: dict, sample_git_repo: str, monkeypatch
):
    repo_id = await _create(client, auth_headers, sample_git_repo)
    base = f"/api/repositories/{repo_id}"
    await client.post(f"{base}/index", headers=auth_headers)

    monkeypatch.setattr(settings, "MAX_INDEX_CHUNKS", 1)
    again = await client.post(f"{base}/index", headers=auth_headers)

    assert again.json()["index_status"] == "failed"
    assert again.json()["index_error"]
    found = await client.post(f"{base}/search", json={"query": "sqlalchemy"}, headers=auth_headers)
    assert found.status_code == 200
    assert found.json()["results"]


async def test_other_users_cannot_search(client: AsyncClient, auth_headers: dict, sample_git_repo: str):
    repo_id = await _create(client, auth_headers, sample_git_repo)
    credentials = {"email": "other@example.com", "password": "supersecret123"}
    await client.post("/api/auth/register", json=credentials)
    token = (await client.post("/api/auth/login", json=credentials)).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    for method, path in (("post", "index"), ("get", "index"), ("post", "search")):
        kwargs = {"json": {"query": "x"}} if path == "search" else {}
        response = await getattr(client, method)(
            f"/api/repositories/{repo_id}/{path}", headers=headers, **kwargs
        )
        assert response.status_code == 404
