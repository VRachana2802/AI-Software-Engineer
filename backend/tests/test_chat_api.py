"""The assistant end to end, with the chat model replaced by a fake."""
import pytest
from httpx import AsyncClient

from app.agents.assistant import llm
from app.agents.assistant.prompts import AGENT_PROMPTS, ROUTER_PROMPT
from app.core.config import settings


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "INDEX_DIR", str(tmp_path / "indexes"))
    monkeypatch.setattr(settings, "REPO_CLONE_DIR", str(tmp_path / "clones"))
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "")


class FakeModel:
    def __init__(self):
        self.calls: list[tuple[str, str]] = []
        self.route = "ask"

    async def __call__(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        return self.route if system == ROUTER_PROMPT else f"answer {len(self.calls)}"


@pytest.fixture
def model(monkeypatch) -> FakeModel:
    fake = FakeModel()
    monkeypatch.setattr(llm, "complete", fake)
    return fake


@pytest.fixture
async def base(client: AsyncClient, auth_headers: dict, sample_git_repo: str) -> str:
    created = await client.post("/api/repositories", json={"url": sample_git_repo}, headers=auth_headers)
    url = f"/api/repositories/{created.json()['id']}"
    await client.post(f"{url}/index", headers=auth_headers)
    return url


async def _chat(client, headers, base, **body):
    return await client.post(f"{base}/chat", json=body, headers=headers)


@pytest.mark.parametrize("task", ["ask", "plan", "code", "test", "docs"])
async def test_router_sends_request_to_the_chosen_agent(client, auth_headers, base, model, task):
    model.route = f" {task.upper()}.\n"

    response = await _chat(client, auth_headers, base, message="FastAPI app")

    assert response.status_code == 200
    assert response.json()["task"] == task
    system, user = model.calls[-1]
    assert system == AGENT_PROMPTS[task]
    assert "app/main.py" in user
    assert any(s["path"] == "app/main.py" for s in response.json()["sources"])


async def test_unclear_routing_falls_back_to_ask(client, auth_headers, base, model):
    model.route = "I think this might be code"
    response = await _chat(client, auth_headers, base, message="hmm")
    assert response.json()["task"] == "ask"


async def test_explicit_task_and_diff_skip_the_router(client, auth_headers, base, model):
    await _chat(client, auth_headers, base, message="go", task="docs")
    review = await _chat(client, auth_headers, base, message="look", diff="+ password = 'x'")

    assert review.json()["task"] == "review"
    assert "+ password = 'x'" in model.calls[-1][1]
    assert all(system != ROUTER_PROMPT for system, _ in model.calls)


async def test_review_without_diff_is_rejected(client, auth_headers, base, model):
    response = await _chat(client, auth_headers, base, message="review", task="review")
    assert response.status_code == 422
    assert model.calls == []


async def test_memory_is_reused_listed_and_cleared(client, auth_headers, base, model):
    await _chat(client, auth_headers, base, message="first question", task="ask")
    await _chat(client, auth_headers, base, message="second question", task="ask")

    assert "user: first question\n\nassistant: answer 1" in model.calls[-1][1]
    listed = await client.get(f"{base}/chat", headers=auth_headers)
    assert [m["content"] for m in listed.json()] == [
        "first question", "answer 1", "second question", "answer 2",
    ]

    assert (await client.delete(f"{base}/chat", headers=auth_headers)).status_code == 204
    assert (await client.get(f"{base}/chat", headers=auth_headers)).json() == []


async def test_missing_api_key_gives_503_and_saves_nothing(client, auth_headers, base):
    response = await _chat(client, auth_headers, base, message="hi")
    assert response.status_code == 503
    assert "OPENAI_API_KEY" in response.json()["detail"]
    assert (await client.get(f"{base}/chat", headers=auth_headers)).json() == []


async def test_model_failure_gives_502_without_leaking_details(client, auth_headers, base, monkeypatch):
    async def broken(system, user):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(llm, "complete", broken)
    response = await _chat(client, auth_headers, base, message="hi")

    assert response.status_code == 502
    assert "secret" not in response.text


async def test_chat_requires_an_index(client, auth_headers, sample_git_repo, model):
    created = await client.post("/api/repositories", json={"url": sample_git_repo}, headers=auth_headers)
    response = await _chat(client, auth_headers, f"/api/repositories/{created.json()['id']}", message="hi")
    assert response.status_code == 409


async def test_other_users_cannot_reach_the_conversation(client, base, model):
    credentials = {"email": "other@example.com", "password": "supersecret123"}
    await client.post("/api/auth/register", json=credentials)
    token = (await client.post("/api/auth/login", json=credentials)).json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert (await _chat(client, headers, base, message="hi")).status_code == 404
    assert (await client.get(f"{base}/chat", headers=headers)).status_code == 404
    assert (await client.delete(f"{base}/chat", headers=headers)).status_code == 404
