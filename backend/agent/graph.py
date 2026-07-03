from langgraph.graph import StateGraph, END
from .state import AgentState
from .nodes import classify_node, retrieve_node, analyze_node, draft_node


def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("classify", classify_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("analyze", analyze_node)
    graph.add_node("draft", draft_node)

    graph.set_entry_point("classify")
    graph.add_edge("classify", "retrieve")
    graph.add_edge("retrieve", "analyze")
    graph.add_edge("analyze", "draft")
    graph.add_edge("draft", END)

    return graph.compile()


analyzer_graph = build_graph()


def run_analysis(
    raw_log: str,
    platform: str = "SPR-HBM",
    build_id: str = "unknown",
) -> dict:
    initial_state: AgentState = {
        "raw_log": raw_log,
        "platform": platform,
        "build_id": build_id,
        "failure_type": None,
        "component": None,
        "severity": None,
        "keywords": None,
        "similar_cases": None,
        "root_cause": None,
        "confidence": None,
        "confidence_label": None,
        "affected_components": None,
        "explanation": None,
        "recommended_actions": None,
        "bug_report_title": None,
        "bug_report_description": None,
        "error": None,
        "current_step": None,
        "mock_mode": None,
    }

    try:
        result = analyzer_graph.invoke(initial_state)
        return result
    except Exception as e:
        return {**initial_state, "error": str(e)}