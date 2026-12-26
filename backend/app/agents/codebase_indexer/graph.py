"""
LangGraph workflow for the Codebase Indexer agent.

    clone_repository -> chunk_code -> embed_and_store -> cleanup_clone -> END
"""
from langgraph.graph import END, StateGraph

from app.agents.codebase_indexer.nodes import chunk_code, embed_and_store
from app.agents.repo_analyzer.nodes import cleanup_clone, clone_repository
from app.agents.state import CodebaseIndexerState


def build_codebase_indexer_graph():
    graph = StateGraph(CodebaseIndexerState)

    graph.add_node("clone_repository", clone_repository)
    graph.add_node("chunk_code", chunk_code)
    graph.add_node("embed_and_store", embed_and_store)
    graph.add_node("cleanup_clone", cleanup_clone)

    graph.set_entry_point("clone_repository")
    graph.add_edge("clone_repository", "chunk_code")
    graph.add_edge("chunk_code", "embed_and_store")
    graph.add_edge("embed_and_store", "cleanup_clone")
    graph.add_edge("cleanup_clone", END)

    return graph.compile()


codebase_indexer_graph = build_codebase_indexer_graph()


async def run_codebase_indexer(
    repository_id: str, repo_url: str, branch: str | None, clone_dir: str
) -> CodebaseIndexerState:
    return await codebase_indexer_graph.ainvoke(
        {
            "repository_id": repository_id,
            "repo_url": repo_url,
            "branch": branch,
            "clone_dir": clone_dir,
        }
    )
