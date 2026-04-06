import concurrent.futures
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.agent_service import AgentExecutionError, run_agent
from app.services.neo4j_query_service import get_query_context, refresh_query_runtime

router = APIRouter()
logger = logging.getLogger(__name__)
_AGENT_EXECUTOR = concurrent.futures.ThreadPoolExecutor(
    max_workers=settings.AGENT_EXECUTOR_MAX_WORKERS,
    thread_name_prefix="agent-api",
)


def _error_detail(code: str, message: str, recoverable: bool = True) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "recoverable": recoverable,
    }


class ChatRequest(BaseModel):
    message: str
    thread_id: str = "default-thread"


class ChatResponse(BaseModel):
    reply: str
    used_tools: list[str] = Field(default_factory=list)
    used_graph_tools: bool = False
    graph_context: dict[str, Any] | None = None
    graphiti_memories: list[str] = Field(default_factory=list)


class GraphContextRequest(BaseModel):
    message: str
    thread_id: str = "default-thread"
    limit: int = Field(default=5, ge=1, le=20)


class GraphContextResponse(BaseModel):
    context: dict[str, Any]


class ReloadResponse(BaseModel):
    neo4j_available: bool
    message: str = ""
    overview: dict[str, Any] = Field(default_factory=dict)
    instance_overview: dict[str, Any] = Field(default_factory=dict)


@router.post("/chat", response_model=ChatResponse)
def chat_with_agent(request: ChatRequest):
    try:
        logger.info("Agent /chat request | thread_id=%s | message=%s", request.thread_id, request.message)
        future = _AGENT_EXECUTOR.submit(run_agent, request.message, request.thread_id)
        try:
            result = future.result(timeout=settings.AGENT_CHAT_TIMEOUT_SECONDS)
        except concurrent.futures.TimeoutError:
            logger.warning("Agent /chat timeout | thread_id=%s", request.thread_id)
            future.cancel()
            raise HTTPException(
                status_code=504,
                detail=_error_detail(
                    code="AGENT_CHAT_TIMEOUT",
                    message=f"Agent 回答超时（>{settings.AGENT_CHAT_TIMEOUT_SECONDS}秒），请重试或简化问题。",
                ),
            )

        if isinstance(result, str):
            payload: dict[str, Any] = {
                "reply": result,
                "used_tools": [],
                "used_graph_tools": False,
                "graph_context": None,
                "graphiti_memories": [],
            }
        elif isinstance(result, dict):
            payload = {
                "reply": str(result.get("reply") or "").strip(),
                "used_tools": list(result.get("used_tools") or []),
                "used_graph_tools": bool(result.get("used_graph_tools")),
                "graph_context": result.get("graph_context") if isinstance(result.get("graph_context"), dict) else None,
                "graphiti_memories": list(result.get("graphiti_memories") or []),
            }
        else:
            payload = {
                "reply": "",
                "used_tools": [],
                "used_graph_tools": False,
                "graph_context": None,
                "graphiti_memories": [],
            }

        if not payload["reply"]:
            raise HTTPException(
                status_code=500,
                detail=_error_detail(
                    code="AGENT_EMPTY_REPLY",
                    message="Agent 未返回有效回答，请稍后重试。",
                    recoverable=False,
                ),
            )

        if payload["reply"] == "处理问题时出现异常，请稍后重试。":
            raise HTTPException(
                status_code=502,
                detail=_error_detail(
                    code="AGENT_RUNTIME_ERROR",
                    message="Agent 执行失败，请检查后端日志或稍后重试。",
                ),
            )

        logger.info(
            "Agent /chat response | thread_id=%s | used_tools=%s | used_graph_tools=%s | reply=%s",
            request.thread_id,
            payload["used_tools"],
            payload["used_graph_tools"],
            payload["reply"],
        )
        return payload
    except AgentExecutionError as e:
        raise HTTPException(
            status_code=e.status_code,
            detail=_error_detail(
                code=e.code,
                message=e.message,
                recoverable=e.recoverable,
            ),
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Agent /chat failed | thread_id=%s", request.thread_id)
        raise HTTPException(
            status_code=500,
            detail=_error_detail(
                code="AGENT_CHAT_UNEXPECTED_ERROR",
                message=f"Agent 聊天接口异常：{e}",
                recoverable=False,
            ),
        )


@router.post("/context", response_model=GraphContextResponse)
def get_agent_context(request: GraphContextRequest):
    try:
        logger.info(
            "Agent /context request | thread_id=%s | limit=%s | message=%s",
            request.thread_id,
            request.limit,
            request.message,
        )
        future = _AGENT_EXECUTOR.submit(
            get_query_context,
            request.message,
            request.thread_id,
            request.limit,
        )
        try:
            context = future.result(timeout=settings.AGENT_CONTEXT_TIMEOUT_SECONDS)
        except concurrent.futures.TimeoutError:
            logger.warning("Agent /context timeout | thread_id=%s", request.thread_id)
            future.cancel()
            raise HTTPException(
                status_code=504,
                detail=_error_detail(
                    code="AGENT_CONTEXT_TIMEOUT",
                    message=f"图上下文查询超时（>{settings.AGENT_CONTEXT_TIMEOUT_SECONDS}秒），请稍后重试。",
                ),
            )

        logger.info(
            "Agent /context response | thread_id=%s | neo4j_available=%s | entity_count=%s | relation_count=%s",
            request.thread_id,
            context.get("neo4j_available"),
            len(context.get("matched_entities") or []),
            len(context.get("related_relations") or []),
        )
        return {"context": context}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Agent /context failed | thread_id=%s", request.thread_id)
        raise HTTPException(
            status_code=500,
            detail=_error_detail(
                code="AGENT_CONTEXT_UNEXPECTED_ERROR",
                message=f"图上下文接口异常：{e}",
                recoverable=False,
            ),
        )


@router.post("/reload", response_model=ReloadResponse)
def reload_agent_runtime():
    try:
        logger.info("Agent /reload request")
        future = _AGENT_EXECUTOR.submit(refresh_query_runtime)
        try:
            payload = future.result(timeout=settings.AGENT_CONTEXT_TIMEOUT_SECONDS)
        except concurrent.futures.TimeoutError:
            logger.warning("Agent /reload timeout")
            future.cancel()
            raise HTTPException(
                status_code=504,
                detail=_error_detail(
                    code="AGENT_RELOAD_TIMEOUT",
                    message=f"Neo4j 重载超时（>{settings.AGENT_CONTEXT_TIMEOUT_SECONDS}秒），请稍后重试。",
                ),
            )
        logger.info(
            "Agent /reload response | neo4j_available=%s | ontology_stats=%s | instance_stats=%s",
            payload.get("neo4j_available"),
            (payload.get("overview") or {}).get("stats", {}),
            (payload.get("instance_overview") or {}).get("stats", {}),
        )
        return payload
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Agent /reload failed")
        raise HTTPException(
            status_code=500,
            detail=_error_detail(
                code="AGENT_RELOAD_UNEXPECTED_ERROR",
                message=f"Neo4j 重载接口异常：{e}",
                recoverable=False,
            ),
        )
