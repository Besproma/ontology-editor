import asyncio
import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any, Optional
from urllib.parse import urlparse, urlunparse

from app.core.config import settings

try:
    from app.services.graphiti_gateway_client import GraphitiGatewayResponsesClient
    from app.services.graphiti_local_embedder import GraphitiLocalEmbedder
    from app.services.graphiti_local_reranker import GraphitiLocalReranker
    from graphiti_core import Graphiti
    from graphiti_core.llm_client import LLMConfig
    from graphiti_core.nodes import EpisodeType
except Exception:  # pragma: no cover - optional dependency fallback
    GraphitiGatewayResponsesClient = None
    GraphitiLocalEmbedder = None
    GraphitiLocalReranker = None
    Graphiti = None
    LLMConfig = None
    EpisodeType = None

try:
    from neo4j import GraphDatabase
except Exception:  # pragma: no cover - optional dependency fallback
    GraphDatabase = None

logger = logging.getLogger(__name__)

_GRAPHITI_EXPECTED_INDEX_NAMES = {
    "entity_uuid",
    "node_name_and_summary",
    "episode_content",
    "episode_uuid",
    "valid_at_episodic_index",
    "invalid_at_edge_index",
    "expired_at_edge_index",
    "created_at_edge_index",
    "edge_name_and_fact",
    "name_edge_index",
}


def _graphiti_group_id(thread_id: str) -> str:
    raw = (thread_id or "default-thread").strip()
    sanitized = "".join(char if char.isalnum() else "_" for char in raw)
    return f"graphiti_memory_{sanitized or 'default_thread'}"


def _truncate_text(value: str, max_len: int = 2000) -> str:
    if len(value) <= max_len:
        return value
    return f"{value[:max_len]}...(truncated)"


def _extract_fact(item: Any) -> str:
    if isinstance(item, dict):
        for key in ("fact", "text", "content", "summary"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return ""

    for attr in ("fact", "text", "content", "summary"):
        value = getattr(item, attr, None)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _is_equivalent_schema_exists_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return (
        "equivalentschemarulealreadyexists" in message
        or "equivalent index already exists" in message
        or "equivalent constraint already exists" in message
    )


def _is_not_found_endpoint_error(exc: Exception) -> bool:
    message = str(exc).lower()
    return "404" in message and "not found" in message


def _resolve_graphiti_api_key() -> str:
    return settings.GRAPHITI_API_KEY.strip()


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


def _resolve_graphiti_base_url() -> str:
    return _normalize_openai_base_url(settings.GRAPHITI_BASE_URL.strip())


def _resolve_embedding_model_name() -> str:
    configured_model = settings.GRAPHITI_EMBEDDING_MODEL_NAME.strip() or "text-embedding-3-small"
    # Embeddings endpoint cannot use chat/completion models (e.g. gpt-5.4).
    if configured_model.startswith("gpt-"):
        logger.warning(
            "Invalid Graphiti embedding model '%s'. Fallback to text-embedding-3-small.",
            configured_model,
        )
        return "text-embedding-3-small"
    return configured_model


def _build_graphiti_client() -> Any:
    graphiti_api_key = _resolve_graphiti_api_key()
    graphiti_base_url = _resolve_graphiti_base_url() or None
    llm_model = settings.GRAPHITI_LLM_MODEL_NAME.strip() or None
    llm_small_model = settings.GRAPHITI_LLM_SMALL_MODEL_NAME.strip() or None
    embedder_model = _resolve_embedding_model_name()
    reranker_model = settings.GRAPHITI_RERANKER_MODEL_NAME.strip() or llm_small_model or None

    llm_config = LLMConfig(
        api_key=graphiti_api_key,
        model=llm_model,
        small_model=llm_small_model,
        base_url=graphiti_base_url,
        temperature=settings.GRAPHITI_LLM_TEMPERATURE,
        max_tokens=settings.GRAPHITI_LLM_MAX_TOKENS,
    )
    logger.info(
        "Graphiti client config | llm_model=%s | small_model=%s | embedder_model=%s(local) | reranker_model=%s(local) | base_url=%s",
        llm_model or "<default>",
        llm_small_model or "<default>",
        embedder_model,
        reranker_model or "<default>",
        graphiti_base_url or "<missing>",
    )
    return Graphiti(
        settings.NEO4J_URI,
        settings.NEO4J_USER,
        settings.NEO4J_PASSWORD,
        llm_client=GraphitiGatewayResponsesClient(config=llm_config),
        embedder=GraphitiLocalEmbedder(),
        cross_encoder=GraphitiLocalReranker(),
    )


def _sync_await(coro):
    try:
        return asyncio.run(coro)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()


class GraphitiMemoryService:
    def __init__(self) -> None:
        self._indices_initialized = False
        self._indices_init_started = False
        self._error_cooldown_until = 0.0
        self._error_cooldown_reason = ""

    def is_enabled(self) -> bool:
        return bool(settings.GRAPHITI_MEMORY_ENABLED)

    def _in_error_cooldown(self) -> bool:
        return time.time() < self._error_cooldown_until

    def _set_error_cooldown(self, reason: str) -> None:
        cooldown_seconds = max(1, int(settings.GRAPHITI_ERROR_COOLDOWN_SECONDS))
        self._error_cooldown_until = time.time() + cooldown_seconds
        self._error_cooldown_reason = reason
        logger.warning(
            "Graphiti memory enters cooldown | seconds=%s | reason=%s",
            cooldown_seconds,
            _truncate_text(reason, max_len=500),
        )

    def _clear_error_cooldown(self) -> None:
        self._error_cooldown_until = 0.0
        self._error_cooldown_reason = ""

    def _has_expected_graphiti_indexes(self) -> bool:
        if GraphDatabase is None:
            return False

        driver = None
        try:
            driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
            )
            with driver.session(database=settings.NEO4J_DATABASE) as session:
                record = session.run("SHOW INDEXES YIELD name RETURN collect(name) AS names").single()
            existing_names = set(record["names"] or [])
            missing = _GRAPHITI_EXPECTED_INDEX_NAMES - existing_names
            if missing:
                logger.info(
                    "Graphiti index pre-check | missing=%s",
                    sorted(missing),
                )
                return False

            logger.info("Graphiti index pre-check | all expected indexes already exist, skip init")
            return True
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.info("Graphiti index pre-check skipped | reason=%s", exc)
            return False
        finally:
            if driver is not None:
                driver.close()

    def _start_index_init_in_background(self, client: Any) -> None:
        if self._indices_init_started or self._indices_initialized:
            return

        self._indices_init_started = True

        def _runner() -> None:
            try:
                _sync_await(client.build_indices_and_constraints())
                self._clear_error_cooldown()
                logger.info("Graphiti indices initialized")
            except Exception as exc:  # pragma: no cover - external dependency/runtime
                if _is_equivalent_schema_exists_error(exc):
                    logger.info(
                        "Graphiti indices already exist, skip init | detail=%s",
                        _truncate_text(str(exc), max_len=500),
                    )
                else:
                    logger.warning("Graphiti index initialization failed: %s", exc)
                    if _is_not_found_endpoint_error(exc):
                        self._set_error_cooldown(str(exc))
            finally:
                self._indices_initialized = True

        threading.Thread(
            target=_runner,
            name="graphiti-index-init",
            daemon=True,
        ).start()
        logger.info("Graphiti index initialization started in background")

    def is_available(self) -> tuple[bool, str]:
        if not self.is_enabled():
            return False, "Graphiti memory disabled by config."
        if self._in_error_cooldown():
            remaining = max(1, int(self._error_cooldown_until - time.time()))
            return (
                False,
                f"Graphiti memory is cooling down ({remaining}s): {self._error_cooldown_reason}",
            )
        if (
            Graphiti is None
            or EpisodeType is None
            or GraphitiLocalEmbedder is None
            or GraphitiLocalReranker is None
            or LLMConfig is None
            or GraphitiGatewayResponsesClient is None
        ):
            return False, "graphiti-core dependency is not installed."
        if not _resolve_graphiti_api_key() or not _resolve_graphiti_base_url():
            return (
                False,
                "GRAPHITI_API_KEY or GRAPHITI_BASE_URL is missing, Graphiti memory is disabled for this runtime.",
            )
        return True, ""

    async def _init_indices_if_needed(self, client: Any) -> None:
        if self._indices_initialized or self._indices_init_started:
            return
        if not settings.GRAPHITI_MEMORY_INIT_INDICES:
            self._indices_initialized = True
            return
        if self._has_expected_graphiti_indexes():
            self._indices_initialized = True
            return

        self._start_index_init_in_background(client)

    async def _add_memory_async(
        self,
        thread_id: str,
        user_input: str,
        assistant_reply: str,
        graph_context: dict[str, Any],
    ) -> bool:
        available, message = self.is_available()
        if not available:
            logger.info("Skip Graphiti add memory | reason=%s", message)
            return False

        try:
            client = _build_graphiti_client()
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.warning("Graphiti client init failed (add memory) | error=%s", exc)
            return False
        await self._init_indices_if_needed(client)

        context_snapshot = {
            "neo4j_available": graph_context.get("neo4j_available"),
            "used_keywords": graph_context.get("used_keywords"),
            "entity_count": len(graph_context.get("matched_entities") or []),
            "relation_count": len(graph_context.get("related_relations") or []),
        }
        episode_body = (
            f"[thread] {thread_id}\n"
            f"[user] {user_input}\n"
            f"[assistant] {assistant_reply}\n"
            f"[context] {context_snapshot}"
        )
        episode_name = f"{settings.GRAPHITI_MEMORY_EPISODE_PREFIX}-{thread_id}"
        group_id = _graphiti_group_id(thread_id)

        try:
            timeout_seconds = max(1, int(settings.GRAPHITI_OPERATION_TIMEOUT_SECONDS))
            await asyncio.wait_for(
                client.add_episode(
                    name=episode_name,
                    episode_body=episode_body,
                    source_description=settings.GRAPHITI_MEMORY_SOURCE_DESCRIPTION,
                    reference_time=datetime.now(timezone.utc),
                    source=EpisodeType.text,
                    group_id=group_id,
                ),
                timeout=timeout_seconds,
            )
            self._clear_error_cooldown()
            logger.info(
                "Graphiti memory added | thread_id=%s | episode_name=%s | group_id=%s",
                thread_id,
                episode_name,
                group_id,
            )
            return True
        except asyncio.TimeoutError:
            logger.warning(
                "Graphiti add memory timeout | thread_id=%s | timeout=%ss",
                thread_id,
                settings.GRAPHITI_OPERATION_TIMEOUT_SECONDS,
            )
            return False
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.warning("Graphiti add memory failed | thread_id=%s | error=%s", thread_id, exc)
            if _is_not_found_endpoint_error(exc):
                self._set_error_cooldown(str(exc))
            return False

    async def _search_memory_async(self, query: str, thread_id: str, limit: int) -> list[str]:
        available, message = self.is_available()
        if not available:
            logger.info("Skip Graphiti search | reason=%s", message)
            return []

        try:
            client = _build_graphiti_client()
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.warning("Graphiti client init failed (search memory) | error=%s", exc)
            return []
        await self._init_indices_if_needed(client)

        memory_query = f"thread {thread_id}; user question: {query}"
        group_id = _graphiti_group_id(thread_id)
        try:
            timeout_seconds = max(1, int(settings.GRAPHITI_OPERATION_TIMEOUT_SECONDS))
            raw_results = await asyncio.wait_for(
                client.search(memory_query, group_ids=[group_id], num_results=limit),
                timeout=timeout_seconds,
            )
            facts: list[str] = []
            for item in raw_results or []:
                fact = _extract_fact(item)
                if fact and fact not in facts:
                    facts.append(fact)

            self._clear_error_cooldown()
            logger.info(
                "Graphiti search done | thread_id=%s | query=%s | results=%s",
                thread_id,
                _truncate_text(memory_query),
                len(facts),
            )
            return facts[:limit]
        except asyncio.TimeoutError:
            logger.warning(
                "Graphiti search timeout | thread_id=%s | query=%s | timeout=%ss",
                thread_id,
                _truncate_text(memory_query),
                settings.GRAPHITI_OPERATION_TIMEOUT_SECONDS,
            )
            return []
        except Exception as exc:  # pragma: no cover - external dependency/runtime
            logger.warning(
                "Graphiti search failed | thread_id=%s | query=%s | error=%s",
                thread_id,
                _truncate_text(memory_query),
                exc,
            )
            if _is_not_found_endpoint_error(exc):
                self._set_error_cooldown(str(exc))
            return []

    def add_memory(
        self,
        thread_id: str,
        user_input: str,
        assistant_reply: str,
        graph_context: dict[str, Any],
    ) -> bool:
        return bool(
            _sync_await(
                self._add_memory_async(
                    thread_id=thread_id,
                    user_input=user_input,
                    assistant_reply=assistant_reply,
                    graph_context=graph_context,
                )
            )
        )

    def search_memory(self, query: str, thread_id: str, limit: Optional[int] = None) -> list[str]:
        effective_limit = limit or settings.GRAPHITI_MEMORY_MAX_RESULTS
        return list(
            _sync_await(
                self._search_memory_async(
                    query=query,
                    thread_id=thread_id,
                    limit=effective_limit,
                )
            )
        )


graphiti_memory_service = GraphitiMemoryService()


def get_graphiti_memory(query: str, thread_id: str, limit: Optional[int] = None) -> list[str]:
    return graphiti_memory_service.search_memory(query=query, thread_id=thread_id, limit=limit)


def write_graphiti_memory(
    thread_id: str,
    user_input: str,
    assistant_reply: str,
    graph_context: dict[str, Any],
) -> bool:
    return graphiti_memory_service.add_memory(
        thread_id=thread_id,
        user_input=user_input,
        assistant_reply=assistant_reply,
        graph_context=graph_context,
    )
