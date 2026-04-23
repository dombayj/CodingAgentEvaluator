from typing import Annotated, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from agent.tools import make_tools, trajectory
from agent.evaluator import score_trajectory

MAX_TURNS = 15

class EvalState(TypedDict):
    messages: Annotated[list, add_messages]
    repo_path: str
    turn_count: int
    done: bool
    final_score: dict | None

def build_graph(repo_path: str, model_name: str = "gpt-4o"):
    tools = make_tools(repo_path)
    llm = ChatOpenAI(model=model_name).bind_tools(tools)
    llm_forced = llm.bind(tool_choice="required")
    tool_node = ToolNode(tools)

    def agent_node(state: EvalState) -> EvalState:
        model = llm_forced if state["turn_count"] == 0 else llm
        response = model.invoke(state["messages"])
        return {
            **state,
            "messages": [response],
            "turn_count": state["turn_count"] + 1,
        }

    def should_continue(state: EvalState) -> str:
        last = state["messages"][-1]
        if not getattr(last, "tool_calls", None) or state["turn_count"] >= MAX_TURNS:
            return "evaluate"
        return "tools"

    def evaluator_node(state: EvalState) -> EvalState:
        score = score_trajectory(trajectory, state["repo_path"])
        return {**state, "done": True, "final_score": score}

    graph = StateGraph(EvalState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_node("evaluate", evaluator_node)

    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue)
    graph.add_edge("tools", "agent")
    graph.add_edge("evaluate", END)

    return graph.compile()