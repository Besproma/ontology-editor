import json
import logging
from typing import Annotated, Any

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict

logger = logging.getLogger(__name__)

class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
    extracted_labels: list[str]
    mock_data: dict[str, Any]


def understand_intent(state: AgentState) -> dict[str, Any]:
    """Node that extracts entities from the user's message to decide which graph labels to query."""
    messages = state["messages"]
    
    system_prompt = (
        "You are an assistant that helps query a procurement knowledge graph. "
        "Extract the entity labels from the user's question. "
        "Possible labels are: PO, PR, Supplier, Invoice, Contract. "
        "Respond ONLY with a JSON list of strings, e.g., [\"PO\", \"Supplier\"]."
    )
    
    llm = ChatAnthropic(model="claude-3-5-sonnet-20241022", temperature=0)
    invoke_messages = [SystemMessage(content=system_prompt)] + messages
    
    try:
        response = llm.invoke(invoke_messages)
        content = str(response.content).strip()
        
        start_idx = content.find("[")
        end_idx = content.rfind("]") + 1
        
        if start_idx != -1 and end_idx != -1:
            labels = json.loads(content[start_idx:end_idx])
            if not isinstance(labels, list):
                labels = []
        else:
            labels = []
            
    except (Exception, json.JSONDecodeError) as e:
        logger.error(f"Error parsing labels: {e}")
        labels = []
        
    return {"extracted_labels": labels}


def mock_neo4j_query(state: AgentState) -> dict[str, Any]:
    """Node that generates mock Neo4j JSON responses based on extracted labels."""
    labels = state.get("extracted_labels", [])
    mock_data: dict[str, Any] = {}
    
    if "PO" in labels:
        mock_data["PO"] = [{"id": "PO-123", "amount": 5000, "status": "Approved"}]
    if "PR" in labels:
        mock_data["PR"] = [{"id": "PR-456", "department": "IT", "item": "Laptops"}]
    if "Supplier" in labels:
        mock_data["Supplier"] = [{"id": "SUP-789", "name": "Tech Corp", "rating": "A"}]
    if "Invoice" in labels:
        mock_data["Invoice"] = [{"id": "INV-001", "amount": 5000, "paid": True}]
    if "Contract" in labels:
        mock_data["Contract"] = [{"id": "CON-999", "valid_until": "2027-12-31"}]
        
    if not mock_data:
        mock_data = {"info": "No specific entities found to query."}
        
    return {"mock_data": mock_data}


def answer_user(state: AgentState) -> dict[str, Any]:
    """Node that synthesizes the final answer using the original messages and queried mock data."""
    messages = state["messages"]
    mock_data = state.get("mock_data", {})
    
    system_prompt = (
        "You are an assistant that helps query a procurement knowledge graph. "
        "Use the provided database results to answer the user's question accurately. "
        f"Database Results: {json.dumps(mock_data)}"
    )
    
    llm = ChatAnthropic(model="claude-3-5-sonnet-20241022", temperature=0)
    invoke_messages = [SystemMessage(content=system_prompt)] + messages
    
    try:
        response = llm.invoke(invoke_messages)
    except Exception as e:
        logger.error(f"Error answering user: {e}")
        response = SystemMessage(content="An error occurred while answering your question.")
        
    return {"messages": [response]}


def _build_graph() -> StateGraph:
    """Build the LangGraph StateGraph."""
    workflow = StateGraph(AgentState)
    
    workflow.add_node("understand_intent", understand_intent)
    workflow.add_node("mock_neo4j_query", mock_neo4j_query)
    workflow.add_node("answer_user", answer_user)
    
    workflow.add_edge(START, "understand_intent")
    workflow.add_edge("understand_intent", "mock_neo4j_query")
    workflow.add_edge("mock_neo4j_query", "answer_user")
    workflow.add_edge("answer_user", END)
    
    return workflow

# Compile graph with memory
memory = MemorySaver()
app_graph = _build_graph().compile(checkpointer=memory)


def run_agent(user_input: str, thread_id: str) -> str:
    """
    Run the LangGraph agent to answer a user's question.
    
    Args:
        user_input (str): The user's question.
        thread_id (str): The conversation thread ID for memory tracking.
        
    Returns:
        str: The agent's response.
    """
    config = {"configurable": {"thread_id": thread_id}}
    
    try:
        result = app_graph.invoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config
        )
        return str(result["messages"][-1].content)
    except Exception as e:
        logger.error(f"Error running agent: {e}")
        return "I'm sorry, but I encountered an error while processing your request."
