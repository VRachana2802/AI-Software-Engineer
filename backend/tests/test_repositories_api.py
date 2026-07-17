import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_repository_requires_auth(client: AsyncClient):
    response = await client.post("/api/repositories", json={"url": "https://github.com/x/y.git"})
    assert response.status_code == 401


async def test_create_repository(client: AsyncClient, auth_headers: dict):
    response = await client.post(
        "/api/repositories",
        json={"url": "https://github.com/octocat/Hello-World.git", "name": "hello-world"},
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "hello-world"
    assert body["status"] == "pending"


async def test_list_repositories_is_scoped_to_owner(client: AsyncClient, auth_headers: dict):
    await client.post(
        "/api/repositories",
        json={"url": "https://github.com/octocat/Hello-World.git"},
        headers=auth_headers,
    )
    response = await client.get("/api/repositories", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1


async def test_get_nonexistent_repository_returns_404(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/repositories/does-not-exist", headers=auth_headers)
    assert response.status_code == 404


async def test_analyze_repository_end_to_end(
    client: AsyncClient, auth_headers: dict, sample_git_repo: str
):
    """Full stack test: create repo -> trigger real LangGraph analysis -> read result back."""
    create_response = await client.post(
        "/api/repositories",
        json={"url": sample_git_repo, "name": "sample-repo"},
        headers=auth_headers,
    )
    repo_id = create_response.json()["id"]

    analyze_response = await client.post(
        f"/api/repositories/{repo_id}/analyze", headers=auth_headers
    )
    assert analyze_response.status_code == 202
    job_body = analyze_response.json()
    assert job_body["status"] == "completed"

    detail_response = await client.get(f"/api/repositories/{repo_id}", headers=auth_headers)
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["status"] == "ready"
    assert detail["architecture_summary"] is not None
    assert detail["architecture_summary"]["total_files"] > 0
    assert any(
        lang["language"] == "Python" for lang in detail["architecture_summary"]["languages"]
    )

    jobs_response = await client.get(f"/api/repositories/{repo_id}/jobs", headers=auth_headers)
    assert jobs_response.status_code == 200
    assert len(jobs_response.json()) == 1
    assert jobs_response.json()[0]["status"] == "completed"


async def test_analyze_nonexistent_repository_returns_404(client: AsyncClient, auth_headers: dict):
    response = await client.post("/api/repositories/does-not-exist/analyze", headers=auth_headers)
    assert response.status_code == 404


async def test_analyze_repository_records_failure_for_bad_url(
    client: AsyncClient, auth_headers: dict
):
    create_response = await client.post(
        "/api/repositories",
        json={"url": "https://github.com/nonexistent-owner-xyz/nonexistent-repo-xyz.git"},
        headers=auth_headers,
    )
    repo_id = create_response.json()["id"]

    analyze_response = await client.post(
        f"/api/repositories/{repo_id}/analyze", headers=auth_headers
    )
    job_body = analyze_response.json()
    assert job_body["status"] == "failed"
    assert job_body["error_message"] is not None
