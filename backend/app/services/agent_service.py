import json
import logging
import threading
from typing import Annotated, Any, Optional
from urllib.parse import urlparse, urlunparse

from typing_extensions import TypedDict

from app.core.config import settings
from app.services.graphiti_memory_service import get_graphiti_memory, write_graphiti_memory
from app.services.neo4j_query_service import get_query_context

try:
    from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
    from langchain_core.tools import tool
    from langchain_core.utils.function_calling import convert_to_openai_tool
except Exception:  # pragma: no cover - optional dependency fallback
    AIMessage = None
    BaseMessage = None
    HumanMessage = None
    SystemMessage = None
    ToolMessage = None
    tool = None
    convert_to_openai_tool = None

if tool is None:  # pragma: no cover - optional dependency fallback
    def tool(*_args, **_kwargs):
        def _decorator(func):
            return func
        return _decorator

try:
    from openai import OpenAI
except Exception:  # pragma: no cover - optional dependency fallback
    OpenAI = None

try:
    from langgraph.graph import END, START, StateGraph
    from langgraph.graph.message import add_messages
    from langgraph.prebuilt import ToolNode
except Exception:  # pragma: no cover - optional dependency fallback
    END = None
    START = None
    StateGraph = None
    add_messages = None
    ToolNode = None

logger = logging.getLogger(__name__)

_MAX_TOOL_CALL_ROUNDS = 4


if BaseMessage is not None and add_messages is not None:
    MessageState = Annotated[list[BaseMessage], add_messages]
else:  # pragma: no cover - fallback typing only
    MessageState = list[Any]


class AgentState(TypedDict, total=False):
    user_input: str
    thread_id: str
    messages: MessageState
    tool_rounds: int
    graph_context: dict[str, Any]
    graphiti_memories: list[str]
    used_tools: list[str]
    reply: str


class AgentRunResult(TypedDict):
    reply: str
    used_tools: list[str]
    used_graph_tools: bool
    graph_context: dict[str, Any]
    graphiti_memories: list[str]


class AgentExecutionError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int = 502,
        recoverable: bool = True,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.recoverable = recoverable


def _truncate_text(value: str, max_len: int = 3000) -> str:
    if len(value) <= max_len:
        return value
    return f"{value[:max_len]}...(truncated)"


def _normalize_openai_base_url(raw_base_url: str) -> str:
    base_url = (raw_base_url or "").strip()
    if not base_url:
        return ""
    parsed = urlparse(base_url)
    path = (parsed.path or "").rstrip("/")
    if not path:
        parsed = parsed._replace(path="/v1")
        return urlunparse(parsed)
    return base_url


def _content_to_text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("content")
                if isinstance(text, str):
                    parts.append(text)
                else:
                    parts.append(json.dumps(item, ensure_ascii=False))
            else:
                parts.append(str(item))
        return "\n".join(part for part in parts if part)
    if isinstance(content, dict):
        text = content.get("text") or content.get("content")
        if isinstance(text, str):
            return text
        return json.dumps(content, ensure_ascii=False)
    return str(content)


def _safe_json_loads(raw: Any, default: Any) -> Any:
    text = _content_to_text(raw).strip()
    if not text:
        return default
    try:
        return json.loads(text)
    except Exception:
        return default


def _resolve_llm_timeout_seconds() -> int:
    reserved_budget = max(0, int(settings.GRAPHITI_OPERATION_TIMEOUT_SECONDS)) + 6
    endpoint_budget = max(5, int(settings.AGENT_CHAT_TIMEOUT_SECONDS) - reserved_budget)
    return max(5, min(int(settings.AGENT_LLM_TIMEOUT_SECONDS), endpoint_budget))


def _classify_llm_exception(exc: Exception) -> AgentExecutionError:
    text = str(exc).strip() or exc.__class__.__name__
    lowered = text.lower()
    if "404" in lowered and "not found" in lowered:
        return AgentExecutionError(
            code="AGENT_LLM_ENDPOINT_NOT_FOUND",
            message=(
                "模型网关返回 404。当前网关不支持现有调用协议，"
                "请检查 AGENT_LLM_BASE_URL、AGENT_LLM_MODEL_NAME 与 AGENT_LLM_USE_RESPONSES_API 配置。"
            ),
        )
    if "401" in lowered or "unauthorized" in lowered:
        return AgentExecutionError(
            code="AGENT_LLM_UNAUTHORIZED",
            message="模型网关鉴权失败，请检查 AGENT_LLM_API_KEY 是否有效。",
            status_code=401,
            recoverable=False,
        )
    if "403" in lowered or "forbidden" in lowered:
        return AgentExecutionError(
            code="AGENT_LLM_FORBIDDEN",
            message="模型网关拒绝访问，请检查账号权限、模型权限或中转站配额。",
            status_code=403,
        )
    if "400" in lowered or "badrequest" in lowered or "invalid_request" in lowered:
        return AgentExecutionError(
            code="AGENT_LLM_BAD_REQUEST",
            message=f"模型网关拒绝当前请求：{text}",
        )
    return AgentExecutionError(
        code="AGENT_LLM_REQUEST_FAILED",
        message=f"模型网关调用失败：{text}",
    )


def _build_responses_client(timeout_seconds: Optional[int] = None):
    if OpenAI is None or not settings.AGENT_LLM_USE_RESPONSES_API:
        return None
    model_name = settings.AGENT_LLM_MODEL_NAME.strip()
    api_key = settings.AGENT_LLM_API_KEY.strip()
    normalized_base_url = _normalize_openai_base_url(settings.AGENT_LLM_BASE_URL.strip())
    if not model_name or not api_key or not normalized_base_url:
        return None

    effective_timeout = timeout_seconds if timeout_seconds is not None else _resolve_llm_timeout_seconds()
    return OpenAI(base_url=normalized_base_url, api_key=api_key, timeout=effective_timeout)


def _build_result(
    reply: str,
    graph_context: Optional[dict[str, Any]] = None,
    graphiti_memories: Optional[list[str]] = None,
    used_tools: Optional[list[str]] = None,
) -> AgentRunResult:
    effective_tools = list(used_tools or [])
    return {
        "reply": reply.strip() or "处理问题时出现异常，请稍后重试。",
        "used_tools": effective_tools,
        "used_graph_tools": "query_graph_context" in effective_tools,
        "graph_context": graph_context if isinstance(graph_context, dict) else {},
        "graphiti_memories": list(graphiti_memories or []),
    }


@tool("query_graph_context")
def query_graph_context_tool(question: str, thread_id: str, limit: int = 3) -> str:
    """Query Neo4j ontology and procurement instance context by user question and return structured JSON."""
    logger.info(
        "Agent tool query_graph_context start | thread_id=%s | limit=%s | question=%s",
        thread_id,
        limit,
        _truncate_text(question, max_len=800),
    )
    context = get_query_context(question=question, thread_id=thread_id, limit=limit)
    logger.info(
        "Agent tool query_graph_context done | thread_id=%s | entity_count=%s | relation_count=%s | neo4j_available=%s",
        thread_id,
        len(context.get("matched_entities") or []),
        len(context.get("related_relations") or []),
        context.get("neo4j_available"),
    )
    return json.dumps(context, ensure_ascii=False)


@tool("search_graphiti_memory")
def search_graphiti_memory_tool(question: str, thread_id: str, limit: int = 6) -> str:
    """Search Graphiti conversation memory by question and thread id, returning JSON."""
    logger.info(
        "Agent tool search_graphiti_memory start | thread_id=%s | limit=%s | question=%s",
        thread_id,
        limit,
        _truncate_text(question, max_len=800),
    )
    memories = get_graphiti_memory(query=question, thread_id=thread_id, limit=limit)
    logger.info(
        "Agent tool search_graphiti_memory done | thread_id=%s | memory_count=%s",
        thread_id,
        len(memories),
    )
    return json.dumps({"memories": memories}, ensure_ascii=False)


def _is_langchain_tool(tool_obj: Any) -> bool:
    return bool(getattr(tool_obj, "name", "")) and callable(getattr(tool_obj, "invoke", None))


_AGENT_TOOLS = [
    tool_obj
    for tool_obj in [query_graph_context_tool, search_graphiti_memory_tool]
    if _is_langchain_tool(tool_obj)
]


def _convert_tool_for_responses(tool_obj: Any) -> dict[str, Any] | None:
    if convert_to_openai_tool is None:
        return None
    openai_tool = convert_to_openai_tool(tool_obj)
    function_def = openai_tool.get("function") or {}
    name = function_def.get("name")
    if not name:
        return None
    return {
        "type": "function",
        "name": name,
        "description": function_def.get("description") or "",
        "parameters": function_def.get("parameters") or {"type": "object", "properties": {}},
    }


_AGENT_RESPONSE_TOOLS = [
    tool_payload
    for tool_payload in (_convert_tool_for_responses(tool_obj) for tool_obj in _AGENT_TOOLS)
    if isinstance(tool_payload, dict)
]
_TOOL_NODE = ToolNode(_AGENT_TOOLS) if ToolNode is not None and _AGENT_TOOLS else None


def _build_system_prompt(thread_id: str) -> str:
    return (
        "你是企业内部采购领域数据智能分析助手，采用 tool-first 工作流。"
        "\n工作规则："
        "\n1) 先理解用户问题，再自行判断是否需要调用工具。"
        "\n2) 问候、闲聊、概念解释、常识性定义、泛化建议，以及不依赖当前系统真实图事实的问题，可直接回答，不要为了保险而调用工具。"
        "\n3) 只有当你判断回答确实依赖当前系统里的真实图谱事实时，才调用 query_graph_context(question, thread_id)。例如需要确认实体结构、属性明细、实例记录、关系路径、分类标签、当前模型内容或内部业务数据时。"
        "\n4) 只有在你判断需要补充会话历史、跨轮上下文或既往决策时，才调用 search_graphiti_memory(question, thread_id)。"
        "\n5) 不得编造采购数据或图数据；若你没有调用工具，就按通用知识或用户上下文正常回答。若调用后结果为空或数据库不可用，要明确说明。"
        "\n6) 回答使用中文，先结论后依据，尽量简洁。"
        f"\n当前 thread_id={thread_id}"
    )


def _extract_final_ai_reply(messages: list[Any]) -> str:
    if AIMessage is None:
        return ""
    for item in reversed(messages):
        if not isinstance(item, AIMessage):
            continue
        tool_calls = getattr(item, "tool_calls", None) or []
        if tool_calls:
            continue
        text = _content_to_text(getattr(item, "content", "")).strip()
        if text:
            return text
    return ""


def _extract_tool_outputs(messages: list[Any]) -> tuple[dict[str, Any], list[str], list[str]]:
    context: dict[str, Any] = {}
    memories: list[str] = []
    used_tools: list[str] = []
    if ToolMessage is None:
        return context, memories, used_tools

    for item in messages:
        if not isinstance(item, ToolMessage):
            continue
        name = (getattr(item, "name", "") or "").strip()
        if name and name not in used_tools:
            used_tools.append(name)
        payload = _safe_json_loads(getattr(item, "content", ""), default={})

        if name == "query_graph_context" and isinstance(payload, dict):
            context = payload
        elif name == "search_graphiti_memory":
            if isinstance(payload, dict):
                memory_items = payload.get("memories") or []
            elif isinstance(payload, list):
                memory_items = payload
            else:
                memory_items = []
            memories = [str(entry) for entry in memory_items if str(entry).strip()]
    return context, memories, used_tools


def _messages_to_responses_input(messages: list[Any]) -> str:
    transcript: list[str] = []
    for item in messages:
        if SystemMessage is not None and isinstance(item, SystemMessage):
            continue
        if HumanMessage is not None and isinstance(item, HumanMessage):
            text = _content_to_text(getattr(item, "content", "")).strip()
            if text:
                transcript.append(f"[user]\n{text}")
            continue
        if ToolMessage is not None and isinstance(item, ToolMessage):
            name = (getattr(item, "name", "") or "tool").strip()
            text = _content_to_text(getattr(item, "content", "")).strip()
            if text:
                transcript.append(f"[tool:{name}]\n{text}")
            continue
        if AIMessage is not None and isinstance(item, AIMessage):
            tool_calls = getattr(item, "tool_calls", None) or []
            if tool_calls:
                tool_names = [call.get("name") for call in tool_calls if isinstance(call, dict) and call.get("name")]
                if tool_names:
                    transcript.append(f"[assistant_tool_plan]\n{', '.join(tool_names)}")
                continue
            text = _content_to_text(getattr(item, "content", "")).strip()
            if text:
                transcript.append(f"[assistant]\n{text}")

    if len(transcript) == 1 and transcript[0].startswith("[user]\n"):
        return transcript[0][7:]
    return "\n\n".join(transcript).strip()


def _responses_output_to_ai_message(response: Any) -> Any:
    if AIMessage is None:
        raise AgentExecutionError(
            code="AGENT_MESSAGE_RUNTIME_UNAVAILABLE",
            message="LangChain message 依赖未安装，无法构造 Agent 响应。",
            status_code=500,
            recoverable=False,
        )

    tool_calls: list[dict[str, Any]] = []
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) != "function_call":
            continue
        arguments = _safe_json_loads(getattr(item, "arguments", ""), default={})
        if not isinstance(arguments, dict):
            arguments = {}
        tool_calls.append(
            {
                "id": getattr(item, "call_id", None) or getattr(item, "id", None) or f"call_{len(tool_calls) + 1}",
                "name": getattr(item, "name", None) or "",
                "args": arguments,
                "type": "tool_call",
            }
        )

    reply_text = str(getattr(response, "output_text", "") or "").strip()
    return AIMessage(content="" if tool_calls else reply_text, tool_calls=tool_calls)


def _invoke_responses_agent(messages: list[Any], thread_id: str) -> Any:
    client = _build_responses_client()
    if client is None:
        raise AgentExecutionError(
            code="AGENT_LLM_CONFIG_INVALID",
            message=(
                "Agent 模型配置缺失或无效，请检查 "
                "AGENT_LLM_MODEL_NAME、AGENT_LLM_API_KEY、AGENT_LLM_BASE_URL，以及 "
                "AGENT_LLM_USE_RESPONSES_API=true。"
            ),
            status_code=500,
            recoverable=False,
        )

    request_input = _messages_to_responses_input(messages)
    if not request_input:
        raise AgentExecutionError(
            code="AGENT_EMPTY_INPUT",
            message="Agent 未拿到有效输入，无法调用模型。",
            status_code=500,
            recoverable=False,
        )

    request_payload: dict[str, Any] = {
        "model": settings.AGENT_LLM_MODEL_NAME.strip(),
        "instructions": _build_system_prompt(thread_id=thread_id),
        "input": request_input,
    }
    if _AGENT_RESPONSE_TOOLS:
        request_payload["tools"] = _AGENT_RESPONSE_TOOLS
    if settings.AGENT_LLM_TEMPERATURE is not None:
        request_payload["temperature"] = settings.AGENT_LLM_TEMPERATURE

    response = client.responses.create(**request_payload)
    return _responses_output_to_ai_message(response)


def _enqueue_graphiti_memory_write(
    *,
    thread_id: str,
    user_input: str,
    reply: str,
    context: dict[str, Any],
) -> None:
    if not user_input or not reply:
        return

    def _write_task() -> None:
        try:
            success = write_graphiti_memory(
                thread_id=thread_id,
                user_input=user_input,
                assistant_reply=reply,
                graph_context=context,
            )
            logger.info("Agent Graphiti memory write done | thread_id=%s | success=%s", thread_id, success)
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.warning(
                "Agent Graphiti memory write failed in background | thread_id=%s | error=%s",
                thread_id,
                exc,
            )

    thread_name = f"graphiti-memory-{thread_id[:16]}"
    threading.Thread(target=_write_task, name=thread_name, daemon=True).start()


def _node_bootstrap_messages(state: AgentState) -> AgentState:
    user_input = state.get("user_input", "")
    thread_id = state.get("thread_id", "default-thread")
    logger.info("Agent bootstrap | thread_id=%s | input=%s", thread_id, _truncate_text(user_input))

    if HumanMessage is None or SystemMessage is None:
        return {
            "tool_rounds": 0,
            "messages": [],
        }

    return {
        "tool_rounds": 0,
        "messages": [
            SystemMessage(content=_build_system_prompt(thread_id=thread_id)),
            HumanMessage(content=user_input),
        ],
    }


def _node_agent_llm(state: AgentState) -> AgentState:
    thread_id = state.get("thread_id", "default-thread")
    messages = state.get("messages") or []
    tool_round = int(state.get("tool_rounds") or 0) + 1

    if not messages:
        raise AgentExecutionError(
            code="AGENT_LLM_CONFIG_INVALID",
            message="Agent 未拿到有效消息上下文，无法继续推理。",
            status_code=500,
            recoverable=False,
        )

    try:
        logger.info("Agent turn start | thread_id=%s | round=%s", thread_id, tool_round)
        response = _invoke_responses_agent(messages, thread_id)
        tool_calls = getattr(response, "tool_calls", None) or []
        if tool_calls:
            tool_names = [call.get("name") for call in tool_calls if isinstance(call, dict)]
            logger.info("Agent tool decision | thread_id=%s | round=%s | tools=%s", thread_id, tool_round, tool_names)
        else:
            logger.info("Agent tool decision | thread_id=%s | round=%s | tools=[]", thread_id, tool_round)
        return {
            "messages": [response],
            "tool_rounds": tool_round,
        }
    except Exception as exc:  # pragma: no cover - external dependency/runtime
        logger.warning("Agent turn failed | thread_id=%s | error=%s", thread_id, exc)
        raise _classify_llm_exception(exc) from exc


def _route_after_agent_turn(state: AgentState) -> str:
    if state.get("reply"):
        return "end"

    messages = state.get("messages") or []
    if not messages:
        return "finalize"

    latest = messages[-1]
    tool_calls = getattr(latest, "tool_calls", None) or []
    if tool_calls and _TOOL_NODE is not None:
        rounds = int(state.get("tool_rounds") or 0)
        if rounds >= _MAX_TOOL_CALL_ROUNDS:
            logger.warning("Agent tool-call rounds exceeded | rounds=%s", rounds)
            return "finalize"
        return "tools"
    return "finalize"


def _node_finalize_reply(state: AgentState) -> AgentState:
    thread_id = state.get("thread_id", "default-thread")
    messages = state.get("messages") or []

    context, memories, used_tools = _extract_tool_outputs(messages)
    reply = _extract_final_ai_reply(messages)
    if not reply:
        raise AgentExecutionError(
            code="AGENT_EMPTY_REPLY",
            message=(
                "Agent 未生成最终回答。"
                "如果图查询已执行，请检查 AGENT_LLM_USE_RESPONSES_API、模型网关兼容性和模型可用性。"
            ),
        )

    logger.info(
        "Agent reply finalized | thread_id=%s | used_tools=%s | entity_count=%s | relation_count=%s | memory_count=%s",
        thread_id,
        used_tools,
        len(context.get("matched_entities") or []),
        len(context.get("related_relations") or []),
        len(memories),
    )
    return {
        "reply": reply,
        "graph_context": context,
        "graphiti_memories": memories,
        "used_tools": used_tools,
    }


def _build_agent_graph():
    if StateGraph is None or START is None or END is None:
        return None

    workflow = StateGraph(AgentState)
    workflow.add_node("bootstrap_messages", _node_bootstrap_messages)
    workflow.add_node("agent_llm", _node_agent_llm)
    workflow.add_node("finalize_reply", _node_finalize_reply)

    if _TOOL_NODE is not None:
        workflow.add_node("graph_tools", _TOOL_NODE)

    workflow.add_edge(START, "bootstrap_messages")
    workflow.add_edge("bootstrap_messages", "agent_llm")
    workflow.add_conditional_edges(
        "agent_llm",
        _route_after_agent_turn,
        {
            "tools": "graph_tools",
            "finalize": "finalize_reply",
            "end": END,
        },
    )
    if _TOOL_NODE is not None:
        workflow.add_edge("graph_tools", "agent_llm")
    workflow.add_edge("finalize_reply", END)

    return workflow.compile()


_AGENT_GRAPH = _build_agent_graph()


def run_agent(user_input: str, thread_id: str) -> AgentRunResult:
    """Run agent with a tool-first LangChain + LangGraph workflow."""
    try:
        logger.info("Agent run start | thread_id=%s | user_input=%s", thread_id, _truncate_text(user_input))

        if _AGENT_GRAPH is None:
            raise AgentExecutionError(
                code="AGENT_GRAPH_UNAVAILABLE",
                message="LangGraph 依赖未安装或 Agent 工作流初始化失败。",
                status_code=500,
                recoverable=False,
            )
        else:
            state = _AGENT_GRAPH.invoke({"user_input": user_input, "thread_id": thread_id})
            result = _build_result(
                reply=str(state.get("reply") or "").strip(),
                graph_context=state.get("graph_context") if isinstance(state.get("graph_context"), dict) else {},
                graphiti_memories=state.get("graphiti_memories") if isinstance(state.get("graphiti_memories"), list) else [],
                used_tools=state.get("used_tools") if isinstance(state.get("used_tools"), list) else [],
            )

        if result["reply"] != "处理问题时出现异常，请稍后重试。":
            _enqueue_graphiti_memory_write(
                thread_id=thread_id,
                user_input=user_input,
                reply=result["reply"],
                context=result["graph_context"],
            )
        return result
    except AgentExecutionError:
        raise
    except Exception as exc:  # pragma: no cover - runtime safety
        logger.exception("Error running graph agent | thread_id=%s", thread_id)
        raise AgentExecutionError(
            code="AGENT_RUNTIME_ERROR",
            message=f"Agent 执行失败：{exc}",
            recoverable=False,
            status_code=500,
        ) from exc
