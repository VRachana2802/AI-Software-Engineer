"""
LangGraph workflow for the Repository Analyzer agent.

Graph shape:

    clone_repository -> detect_languages -> build_dependency_graph
        -> summarize_architecture -> cleanup_clone -> END

Any node that sets state["error"] short-circuits the remaining analysis
nodes (they each check for it and no-op), but cleanup_clone always runs
so a failed clone never leaves an orphaned directory on disk.
"""
from langgraph.graph import END, StateGraph

from app.agents.repo_analyzer.nodes import (
    build_dependency_graph,
    clone_repository,
    cleanup_clone,
    detect_languages,
    summarize_architecture,
)
from app.agents.state import RepoAnalyzerState


def build_repo_analyzer_graph():
    graph = StateGraph(RepoAnalyzerState)

    graph.add_node("clone_repository", clone_repository)
    graph.add_node("detect_languages", detect_languages)
    graph.add_node("build_dependency_graph", build_dependency_graph)
    graph.add_node("summarize_architecture", summarize_architecture)
    graph.add_node("cleanup_clone", cleanup_clone)

    graph.set_entry_point("clone_repository")
    graph.add_edge("clone_repository", "detect_languages")
    graph.add_edge("detect_languages", "build_dependency_graph")
    graph.add_edge("build_dependency_graph", "summarize_architecture")
    graph.add_edge("summarize_architecture", "cleanup_clone")
    graph.add_edge("cleanup_clone", END)

    return graph.compile()


# Compiled once at import time; LangGraph graphs are cheap and stateless to reuse.
repo_analyzer_graph = build_repo_analyzer_graph()


async def run_repo_analyzer(repo_url: str, branch: str | None, clone_dir: str) -> RepoAnalyzerState:
    """Convenience entrypoint: run the full graph and return the final state."""
    initial_state: RepoAnalyzerState = {
        "repo_url": repo_url,
        "branch": branch,
        "clone_dir": clone_dir,
    }
    final_state = await repo_analyzer_graph.ainvoke(initial_state)
    return final_state
