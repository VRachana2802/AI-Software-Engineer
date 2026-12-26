"""
Nodes for the assistant graph: route, retrieve, then one specialized agent.

Failures are raised (the service turns them into HTTP errors); these nodes
hold no resources that would need a cleanup step.
"""
import asyncio

from app.agents.assistant import llm
from app.agents.assistant.prompts import AGENT_PROMPTS, ROUTER_PROMPT
from app.agents.state import AssistantState
from app.rag.embeddings import get_embedder
from app.rag.store import search_index

TASKS = tuple(AGENT_PROMPTS)
CONTEXT_CHUNKS = 8
_QUERY_CHARS = 4000


async def route_request(state: AssistantState) -> dict:
    """Planner/router: use the caller's task if given, otherwise ask the model."""
    task = state.get("task")
    if task:
        return {"task": task}
    if state.get("diff"):
        return {"task": "review"}
    reply = await llm.complete(ROUTER_PROMPT, state["message"])
    word = reply.strip().lower().strip(".`'\"*")
    return {"task": word if word in TASKS else "ask"}


def _retrieval_query(state: AssistantState) -> str:
    parts = [state["message"]]
    # A follow-up like "now write tests for it" needs the previous question too.
    previous = [m["content"] for m in state.get("history", []) if m["role"] == "user"]
    if previous:
        parts.append(previous[-1])
    if state.get("diff"):
        parts.append(state["diff"])
    return "\n".join(parts)[:_QUERY_CHARS]


async def retrieve_context(state: AssistantState) -> dict:
    """Fetch the most relevant chunks from the repository's search index."""
    embedder = get_embedder()
    vector = await asyncio.to_thread(embedder.embed_query, _retrieval_query(state))
    chunks = await asyncio.to_thread(
        search_index, state["repository_id"], vector, embedder.name, CONTEXT_CHUNKS
    )
    return {"context": chunks}


def build_user_prompt(state: AssistantState) -> str:
    sections = []
    if state.get("history"):
        turns = "\n\n".join(f"{m['role']}: {m['content']}" for m in state["history"])
        sections.append(f"<conversation>\n{turns}\n</conversation>")

    excerpts = "\n\n".join(
        f"--- {c['path']}:{c['start_line']}-{c['end_line']} ---\n{c['content']}"
        for c in state.get("context", [])
    )
    sections.append(f"<code_context>\n{excerpts or '(nothing relevant found)'}\n</code_context>")

    if state.get("diff"):
        sections.append(f"<diff>\n{state['diff']}\n</diff>")
    sections.append(f"Request: {state['message']}")
    return "\n\n".join(sections)


def make_agent_node(task: str):
    async def agent(state: AssistantState) -> dict:
        answer = await llm.complete(AGENT_PROMPTS[task], build_user_prompt(state))
        return {"answer": answer}

    return agent
