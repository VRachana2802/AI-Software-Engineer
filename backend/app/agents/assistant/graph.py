"""
The assistant graph.

    route_request -> retrieve_context -> {ask|plan|code|review|test|docs} -> END
"""
from langgraph.graph import END, StateGraph

from app.agents.assistant.nodes import TASKS, make_agent_node, retrieve_context, route_request
from app.agents.state import AssistantState


def build_assistant_graph():
    graph = StateGraph(AssistantState)
    graph.add_node("route_request", route_request)
    graph.add_node("retrieve_context", retrieve_context)

    # Node names are suffixed so they never collide with state keys.
    agents = {task: f"{task}_agent" for task in TASKS}
    for task, node in agents.items():
        graph.add_node(node, make_agent_node(task))
        graph.add_edge(node, END)

    graph.set_entry_point("route_request")
    graph.add_edge("route_request", "retrieve_context")
    graph.add_conditional_edges("retrieve_context", lambda state: state["task"], agents)
    return graph.compile()


assistant_graph = build_assistant_graph()
