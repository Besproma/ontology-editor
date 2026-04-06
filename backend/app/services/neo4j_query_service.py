import logging
import re
import time
from collections import OrderedDict
from typing import Any, Optional

from app.core.config import settings

try:
    from neo4j import GraphDatabase
except Exception:  # pragma: no cover - optional dependency fallback
    GraphDatabase = None

logger = logging.getLogger(__name__)

_EXCLUDED_REL_TYPES = {
    "HAS_PROPERTY",
    "IN_ENTITY_CATEGORY",
    "IN_PROPERTY_CATEGORY",
    "TAGGED_AS",
    "OUT_RELATION",
    "TO_ENTITY",
    "IN_RELATION_CATEGORY",
}

_INSTANCE_LABEL_ALIASES = {
    "PO": ["采购订单", "订单", "po", "purchase order", "purchaseorder"],
    "POLine": ["采购订单行", "订单行", "po行", "po line", "poline"],
    "PR": ["采购申请", "请购单", "pr", "purchase requisition", "requisition"],
    "PRLine": ["采购申请行", "请购行", "pr行", "pr line", "prline"],
    "Supplier": ["供应商", "supplier", "vendor"],
    "Contract": ["合同", "contract"],
    "GoodsReceipt": ["收货", "收货单", "入库单", "goods receipt", "gr"],
    "Invoice": ["发票", "invoice"],
    "PaymentRequest": ["付款申请", "请款单", "payment request"],
    "Payment": ["付款", "payment"],
    "Requester": ["申请人", "请购人", "requester"],
    "Buyer": ["采购员", "buyer"],
    "Material": ["物料", "料品", "material"],
    "SourcingEvent": ["寻源", "招标", "询价", "比价", "sourcing"],
    "Quotation": ["报价", "报价单", "quotation"],
    "BudgetControl": ["预算", "预算控制", "budget"],
    "Warehouse": ["仓库", "warehouse"],
    "POChange": ["订单变更", "采购订单变更", "po change"],
    "POChangeLine": ["订单变更行", "po change line"],
    "ReturnOrder": ["退货", "退货单", "return order"],
    "CreditMemo": ["贷项通知", "红字发票", "credit memo"],
    "Refund": ["退款", "refund"],
    "AC": ["验收", "验收单", "acceptance"],
    "ACTxn": ["验收事务", "验收记录", "acceptance txn"],
    "Category": ["品类", "category"],
    "DemandDepartment": ["需求部门", "业务部门", "department"],
    "PurchGroup": ["采购组", "采购组织", "purchasing group"],
}

_INSTANCE_PROPERTY_EXCLUDED_KEYS = {
    "embedding",
    "name_embedding",
    "summary_embedding",
    "fact_embedding",
}

_CN_STOPWORDS = {
    "请问",
    "一下",
    "这个",
    "那个",
    "哪些",
    "什么",
    "怎么",
    "如何",
    "关于",
    "以及",
    "还有",
    "数据",
    "信息",
    "模型",
    "图谱",
    "节点",
    "关系",
    "属性",
}

_CN_FILLER_PATTERNS = (
    "有哪些",
    "有什么",
    "是什么",
    "相关",
    "详情",
    "信息",
    "关系",
    "属性",
    "节点",
    "请问",
    "查看",
    "查询",
    "获取",
    "介绍",
    "的",
    "吗",
    "呢",
)


def _truncate_text(value: str, max_len: int = 1200) -> str:
    if len(value) <= max_len:
        return value
    return f"{value[:max_len]}...(truncated)"


def _compact_cypher(query: str) -> str:
    return re.sub(r"\s+", " ", query or "").strip()


def _tokenize_question(question: str) -> list[str]:
    text = (question or "").strip()
    if not text:
        return []

    normalized = re.sub(r"[^\w\u4e00-\u9fff]+", " ", text).strip().lower()
    if not normalized:
        return []

    tokens: list[str] = []
    seen: set[str] = set()

    def add_token(token: str) -> None:
        item = token.strip()
        if not item:
            return
        if item in _CN_STOPWORDS:
            return
        if len(item) < 2 and not item.isalnum():
            return
        if item in seen:
            return
        seen.add(item)
        tokens.append(item)

    for raw in normalized.split():
        add_token(raw)

    for block in re.findall(r"[\u4e00-\u9fff]{2,}", normalized):
        candidate = block
        for filler in _CN_FILLER_PATTERNS:
            candidate = candidate.replace(filler, " ")
        for part in candidate.split():
            add_token(part)

    for word in re.findall(r"[a-zA-Z0-9_]{2,}", normalized):
        add_token(word.lower())
    return tokens


def _normalize_property_value(value: Any, max_len: int = 160) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if len(text) <= max_len:
        return text
    return f"{text[:max_len]}..."


def _infer_property_type(value: Any) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float):
        return "float"
    return "string"


def _strip_entity_suffix(name: str) -> str:
    cleaned = (name or "").strip()
    for suffix in ("节点", "实体", "主数据", "信息", "对象"):
        if cleaned.endswith(suffix):
            cleaned = cleaned[: -len(suffix)]
    return cleaned.strip()


def _extract_primary_instance_label(labels: Any) -> str:
    if not isinstance(labels, list):
        return ""
    for label in labels:
        if label and label != "ProcurementInstance":
            return str(label)
    return ""


def _normalize_instance_record(row: dict[str, Any]) -> dict[str, Any]:
    raw_properties = row.get("raw_properties") or {}
    normalized_properties: list[dict[str, Any]] = []

    if isinstance(raw_properties, dict):
        for key, value in raw_properties.items():
            key_text = str(key or "").strip()
            if not key_text or key_text in _INSTANCE_PROPERTY_EXCLUDED_KEYS:
                continue
            value_text = _normalize_property_value(value)
            if not value_text:
                continue
            normalized_properties.append(
                {
                    "id": key_text,
                    "name": key_text,
                    "data_type": _infer_property_type(value),
                    "value": value_text,
                }
            )

    normalized_properties.sort(key=lambda item: item["name"])
    instance_label = str(row.get("instance_label") or "")
    return {
        "id": str(row.get("id") or ""),
        "name": str(row.get("name") or row.get("id") or ""),
        "description": str(row.get("description") or ""),
        "type": "instance",
        "node_kind": "instance",
        "entity_category": instance_label or "业务实例",
        "instance_label": instance_label,
        "properties": normalized_properties[:8],
    }


def _resolve_instance_labels(tokens: list[str], matched_entities: list[dict[str, Any]]) -> list[str]:
    candidates: list[str] = []
    seen: set[str] = set()

    for token in tokens:
        normalized = token.strip().lower()
        if normalized and normalized not in seen:
            seen.add(normalized)
            candidates.append(normalized)

    for entity in matched_entities:
        for raw_value in (entity.get("name"), entity.get("entity_category"), entity.get("type")):
            cleaned = _strip_entity_suffix(str(raw_value or "")).lower()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                candidates.append(cleaned)

    label_scores: dict[str, int] = {}
    for label, aliases in _INSTANCE_LABEL_ALIASES.items():
        haystacks = [label.lower(), *(alias.lower() for alias in aliases)]
        best_score = 0
        for candidate in candidates:
            if not candidate:
                continue
            for item in haystacks:
                if candidate == item:
                    best_score = max(best_score, 1000 + len(item))
                elif candidate == label.lower():
                    best_score = max(best_score, 800 + len(item))
                elif candidate in item or item in candidate:
                    best_score = max(best_score, 100 + min(len(candidate), len(item)))
        if best_score > 0:
            label_scores[label] = best_score

    if not label_scores:
        return []

    top_score = max(label_scores.values())
    ranked = sorted(label_scores.items(), key=lambda item: (-item[1], item[0]))
    return [label for label, score in ranked if score == top_score][:3]


class Neo4jQueryService:
    def __init__(
        self,
        uri: Optional[str] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        database: Optional[str] = None,
    ) -> None:
        self.uri = uri or settings.NEO4J_URI
        self.user = user or settings.NEO4J_USER
        self.password = password or settings.NEO4J_PASSWORD
        self.database = database or settings.NEO4J_DATABASE
        self._driver = None
        self._thread_memory: OrderedDict[str, list[str]] = OrderedDict()

    def _close_driver(self) -> None:
        if self._driver is None:
            return
        try:
            self._driver.close()
        finally:
            self._driver = None

    def _get_driver(self):
        if GraphDatabase is None:
            return None
        if self._driver is None:
            self._driver = GraphDatabase.driver(self.uri, auth=(self.user, self.password))
        return self._driver

    def _run_read(self, query: str, params: Optional[dict[str, Any]] = None) -> list[dict[str, Any]]:
        driver = self._get_driver()
        if driver is None:
            logger.info("Neo4j read skipped because driver is unavailable")
            return []
        try:
            started_at = time.perf_counter()
            compact_query = _compact_cypher(query)
            logger.info(
                "Neo4j read start | db=%s | query=%s | params=%s",
                self.database,
                _truncate_text(compact_query),
                _truncate_text(str(params or {})),
            )
            with driver.session(database=self.database) as session:
                result = session.run(query, params or {})
                rows = [record.data() for record in result]
                elapsed_ms = int((time.perf_counter() - started_at) * 1000)
                logger.info(
                    "Neo4j read done | rows=%s | elapsed_ms=%s | sample=%s",
                    len(rows),
                    elapsed_ms,
                    _truncate_text(str(rows[0]) if rows else "{}"),
                )
                return rows
        except Exception as exc:  # pragma: no cover - depends on runtime infra
            logger.warning(
                "Neo4j query failed | query=%s | params=%s | error=%s",
                _truncate_text(_compact_cypher(query)),
                _truncate_text(str(params or {})),
                exc,
            )
            return []

    def check_connection(self) -> tuple[bool, str]:
        if GraphDatabase is None:
            logger.warning("Neo4j check failed because python neo4j driver is missing")
            return False, "缺少 neo4j 驱动，请在后端环境安装 neo4j 依赖。"

        logger.info("Neo4j connection check start | uri=%s | db=%s", self.uri, self.database)
        rows = self._run_read("RETURN 1 AS ok")
        if rows and rows[0].get("ok") == 1:
            logger.info("Neo4j connection check success")
            return True, ""
        logger.warning("Neo4j connection check failed | rows=%s", _truncate_text(str(rows)))
        return False, "无法连接 Neo4j，请检查 NEO4J_URI/NEO4J_USER/NEO4J_PASSWORD。"

    def get_graph_overview(self, limit: int = 8) -> dict[str, Any]:
        entities = self._run_read(
            """
            MATCH (e:Entity)
            WHERE e.id IS NOT NULL
            OPTIONAL MATCH (e)-[:HAS_PROPERTY]->(p:Property)
            OPTIONAL MATCH (e)-[:IN_ENTITY_CATEGORY]->(ec:EntityCategory)
            RETURN
                e.id AS id,
                e.name AS name,
                e.description AS description,
                e.type AS type,
                ec.name AS entity_category,
                collect(
                    DISTINCT {
                        id: p.id,
                        name: p.name,
                        data_type: p.data_type,
                        description: p.description
                    }
                ) AS properties
            ORDER BY e.name
            LIMIT $limit
            """,
            {"limit": limit},
        )

        relations = self._run_read(
            """
            MATCH (a:Entity)-[r]->(b:Entity)
            WHERE a.id IS NOT NULL AND b.id IS NOT NULL AND NOT type(r) IN $excluded
            RETURN a.id AS from_id, a.name AS from_name, type(r) AS relation, b.id AS to_id, b.name AS to_name
            LIMIT $limit
            """,
            {"excluded": list(_EXCLUDED_REL_TYPES), "limit": limit * 2},
        )

        stats = self._run_read(
            """
            MATCH (e:Entity)
            WHERE e.id IS NOT NULL
            WITH count(e) AS entity_count
            OPTIONAL MATCH (p:Property)
            WHERE p.id IS NOT NULL
            WITH entity_count, count(p) AS property_count
            OPTIONAL MATCH (a:Entity)-[r]->(b:Entity)
            WHERE a.id IS NOT NULL AND b.id IS NOT NULL AND NOT type(r) IN $excluded
            RETURN entity_count, property_count, count(r) AS relation_count
            """,
            {"excluded": list(_EXCLUDED_REL_TYPES)},
        )
        stat_row = stats[0] if stats else {"entity_count": 0, "property_count": 0, "relation_count": 0}

        normalized_entities: list[dict[str, Any]] = []
        for row in entities:
            props = row.get("properties") or []
            row["properties"] = [item for item in props if item.get("id")][:10]
            normalized_entities.append(row)

        return {
            "stats": stat_row,
            "sample_entities": normalized_entities,
            "sample_relations": relations,
        }

    def search_entities(self, keyword: str, limit: int = 5) -> list[dict[str, Any]]:
        q = (keyword or "").strip().lower()
        if not q:
            return []
        rows = self._run_read(
            """
            MATCH (e:Entity)
            WHERE e.id IS NOT NULL AND (
                  toLower(coalesce(e.name, '')) CONTAINS $q
               OR toLower(coalesce(e.id, '')) CONTAINS $q
               OR toLower(coalesce(e.description, '')) CONTAINS $q
               OR EXISTS {
                    MATCH (e)-[:HAS_PROPERTY]->(p2:Property)
                    WHERE toLower(coalesce(p2.name, '')) CONTAINS $q
                       OR toLower(coalesce(p2.id, '')) CONTAINS $q
               }
            )
            OPTIONAL MATCH (e)-[:HAS_PROPERTY]->(p:Property)
            OPTIONAL MATCH (e)-[:IN_ENTITY_CATEGORY]->(ec:EntityCategory)
            RETURN
                e.id AS id,
                e.name AS name,
                e.description AS description,
                e.type AS type,
                ec.name AS entity_category,
                collect(
                    DISTINCT {
                        id: p.id,
                        name: p.name,
                        data_type: p.data_type,
                        description: p.description
                    }
                ) AS properties
            ORDER BY e.name
            LIMIT $limit
            """,
            {"q": q, "limit": limit},
        )

        normalized: list[dict[str, Any]] = []
        for row in rows:
            props = row.get("properties") or []
            row["properties"] = [item for item in props if item.get("id")][:10]
            normalized.append(row)
        return normalized

    def get_entities_by_ids(self, entity_ids: list[str], limit: int = 5) -> list[dict[str, Any]]:
        ids = [item for item in entity_ids if item]
        if not ids:
            return []
        rows = self._run_read(
            """
            MATCH (e:Entity)
            WHERE e.id IN $ids AND e.id IS NOT NULL
            OPTIONAL MATCH (e)-[:HAS_PROPERTY]->(p:Property)
            OPTIONAL MATCH (e)-[:IN_ENTITY_CATEGORY]->(ec:EntityCategory)
            RETURN
                e.id AS id,
                e.name AS name,
                e.description AS description,
                e.type AS type,
                ec.name AS entity_category,
                collect(
                    DISTINCT {
                        id: p.id,
                        name: p.name,
                        data_type: p.data_type,
                        description: p.description
                    }
                ) AS properties
            LIMIT $limit
            """,
            {"ids": ids, "limit": limit},
        )

        normalized: list[dict[str, Any]] = []
        for row in rows:
            props = row.get("properties") or []
            row["properties"] = [item for item in props if item.get("id")][:10]
            normalized.append(row)
        return normalized

    def get_related_relations(self, entity_ids: list[str], limit: int = 20) -> list[dict[str, Any]]:
        ids = [item for item in entity_ids if item]
        if not ids:
            return []
        rows = self._run_read(
            """
            MATCH (a:Entity)-[r]->(b:Entity)
            WHERE (a.id IN $ids OR b.id IN $ids) AND a.id IS NOT NULL AND b.id IS NOT NULL AND NOT type(r) IN $excluded
            RETURN
                a.id AS from_id,
                a.name AS from_name,
                type(r) AS relation,
                b.id AS to_id,
                b.name AS to_name
            LIMIT $limit
            """,
            {"ids": ids, "excluded": list(_EXCLUDED_REL_TYPES), "limit": limit},
        )

        unique: list[dict[str, Any]] = []
        seen: set[tuple[str, str, str]] = set()
        for row in rows:
            key = (str(row.get("from_id")), str(row.get("relation")), str(row.get("to_id")))
            if key in seen:
                continue
            seen.add(key)
            unique.append(row)
        return unique

    def search_instances(
        self,
        keywords: list[str],
        instance_labels: list[str],
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        effective_keywords = [item for item in keywords if item]
        effective_labels = [item for item in instance_labels if item]
        if not effective_keywords and not effective_labels:
            return []

        rows = self._run_read(
            """
            MATCH (n:ProcurementInstance)
            WITH n, [label IN labels(n) WHERE label <> 'ProcurementInstance'][0] AS instance_label
            WHERE (
                size($keywords) > 0 AND (
                    any(keyword IN $keywords WHERE toLower(coalesce(n.name, '')) CONTAINS keyword)
                    OR any(keyword IN $keywords WHERE toLower(coalesce(n.id, '')) CONTAINS keyword)
                    OR any(keyword IN $keywords WHERE toLower(coalesce(n.entity_code, '')) CONTAINS keyword)
                    OR any(keyword IN $keywords WHERE toLower(coalesce(n.entity_template_id, '')) CONTAINS keyword)
                    OR any(keyword IN $keywords WHERE toLower(coalesce(n.scenario_model_code, '')) CONTAINS keyword)
                )
            ) OR (
                size($instance_labels) > 0 AND instance_label IN $instance_labels
            )
            RETURN
                n.id AS id,
                coalesce(n.name, n.id) AS name,
                instance_label,
                properties(n) AS raw_properties
            ORDER BY name
            LIMIT $limit
            """,
            {
                "keywords": effective_keywords,
                "instance_labels": effective_labels,
                "limit": limit,
            },
        )
        return [_normalize_instance_record(row) for row in rows if row.get("id")]

    def get_instances_by_ids(self, instance_ids: list[str], limit: int = 8) -> list[dict[str, Any]]:
        ids = [item for item in instance_ids if item]
        if not ids:
            return []

        rows = self._run_read(
            """
            MATCH (n:ProcurementInstance)
            WHERE n.id IN $ids
            RETURN
                n.id AS id,
                coalesce(n.name, n.id) AS name,
                [label IN labels(n) WHERE label <> 'ProcurementInstance'][0] AS instance_label,
                properties(n) AS raw_properties
            LIMIT $limit
            """,
            {"ids": ids, "limit": limit},
        )
        return [_normalize_instance_record(row) for row in rows if row.get("id")]

    def get_related_instance_relations(self, instance_ids: list[str], limit: int = 20) -> list[dict[str, Any]]:
        ids = [item for item in instance_ids if item]
        if not ids:
            return []

        rows = self._run_read(
            """
            MATCH (a:ProcurementInstance)-[r]->(b:ProcurementInstance)
            WHERE a.id IN $ids OR b.id IN $ids
            RETURN
                a.id AS from_id,
                coalesce(a.name, a.id) AS from_name,
                type(r) AS relation,
                b.id AS to_id,
                coalesce(b.name, b.id) AS to_name
            LIMIT $limit
            """,
            {"ids": ids, "limit": limit},
        )

        unique: list[dict[str, Any]] = []
        seen: set[tuple[str, str, str]] = set()
        for row in rows:
            key = (str(row.get("from_id")), str(row.get("relation")), str(row.get("to_id")))
            if key in seen:
                continue
            seen.add(key)
            unique.append(row)
        return unique

    def get_instance_overview(self, limit: int = 6) -> dict[str, Any]:
        stats = self._run_read(
            """
            MATCH (n:ProcurementInstance)
            WITH count(n) AS instance_count
            OPTIONAL MATCH (:ProcurementInstance)-[r]->(:ProcurementInstance)
            RETURN instance_count, count(r) AS instance_relation_count
            """,
        )
        label_counts = self._run_read(
            """
            MATCH (n:ProcurementInstance)
            WITH [label IN labels(n) WHERE label <> 'ProcurementInstance'][0] AS instance_label, count(*) AS item_count
            RETURN instance_label AS label, item_count AS count
            ORDER BY count DESC, label
            LIMIT $limit
            """,
            {"limit": limit},
        )
        sample_instances = self._run_read(
            """
            MATCH (n:ProcurementInstance)
            RETURN
                n.id AS id,
                coalesce(n.name, n.id) AS name,
                [label IN labels(n) WHERE label <> 'ProcurementInstance'][0] AS instance_label,
                properties(n) AS raw_properties
            ORDER BY name
            LIMIT $limit
            """,
            {"limit": limit},
        )
        sample_relations = self._run_read(
            """
            MATCH (a:ProcurementInstance)-[r]->(b:ProcurementInstance)
            RETURN
                a.id AS from_id,
                coalesce(a.name, a.id) AS from_name,
                type(r) AS relation,
                b.id AS to_id,
                coalesce(b.name, b.id) AS to_name
            LIMIT $limit
            """,
            {"limit": limit * 2},
        )

        return {
            "stats": stats[0] if stats else {"instance_count": 0, "instance_relation_count": 0},
            "top_instance_labels": label_counts,
            "sample_instances": [_normalize_instance_record(row) for row in sample_instances if row.get("id")],
            "sample_relations": sample_relations,
        }

    def _update_thread_memory(self, thread_id: str, entity_ids: list[str]) -> None:
        if not thread_id or not entity_ids:
            return
        self._thread_memory[thread_id] = entity_ids[:8]
        while len(self._thread_memory) > 100:
            self._thread_memory.popitem(last=False)

    def _get_thread_memory(self, thread_id: str) -> list[str]:
        if not thread_id:
            return []
        return self._thread_memory.get(thread_id, [])

    def refresh_runtime(self) -> dict[str, Any]:
        logger.info("Neo4j runtime refresh start | db=%s", self.database)
        self._thread_memory.clear()
        self._close_driver()
        available, message = self.check_connection()
        snapshot = {
            "neo4j_available": available,
            "message": message,
            "overview": {},
            "instance_overview": {},
        }
        if available:
            snapshot["overview"] = self.get_graph_overview(limit=6)
            snapshot["instance_overview"] = self.get_instance_overview(limit=6)
        logger.info("Neo4j runtime refresh done | snapshot=%s", _truncate_text(str(snapshot), max_len=2500))
        return snapshot

    def build_context(self, question: str, thread_id: str = "default-thread", limit: int = 5) -> dict[str, Any]:
        logger.info(
            "Graph context build start | thread_id=%s | limit=%s | question=%s",
            thread_id,
            limit,
            _truncate_text(question or ""),
        )
        available, message = self.check_connection()
        base: dict[str, Any] = {
            "query": question,
            "neo4j_available": available,
            "message": message,
            "matched_entities": [],
            "related_entities": [],
            "related_relations": [],
            "matched_instances": [],
            "related_instances": [],
            "related_instance_relations": [],
            "overview": {},
            "instance_overview": {},
            "used_keywords": [],
        }
        if not available:
            logger.warning("Graph context build aborted | neo4j_available=false | reason=%s", message)
            return base

        tokens = _tokenize_question(question)
        logger.info("Graph context tokenized | tokens=%s", tokens)
        entity_map: OrderedDict[str, dict[str, Any]] = OrderedDict()
        for token in tokens[:5]:
            entities = self.search_entities(token, limit=limit)
            if entities:
                base["used_keywords"].append(token)
            for item in entities:
                entity_id = str(item.get("id") or "")
                if entity_id and entity_id not in entity_map:
                    entity_map[entity_id] = item
            if len(entity_map) >= limit:
                break

        if not entity_map and self._get_thread_memory(thread_id):
            logger.info("Graph context using thread memory fallback | thread_id=%s", thread_id)
            fallback_entities = self.get_entities_by_ids(self._get_thread_memory(thread_id), limit=limit)
            for item in fallback_entities:
                entity_id = str(item.get("id") or "")
                if entity_id and entity_id not in entity_map:
                    entity_map[entity_id] = item

        entity_ids = list(entity_map.keys())[:limit]
        if entity_ids:
            relations = self.get_related_relations(entity_ids, limit=20)
            related_entity_ids: list[str] = []
            seen_related_entity_ids: set[str] = set(entity_ids)
            for relation in relations:
                for entity_id in [str(relation.get("from_id") or ""), str(relation.get("to_id") or "")]:
                    if not entity_id or entity_id in seen_related_entity_ids:
                        continue
                    seen_related_entity_ids.add(entity_id)
                    related_entity_ids.append(entity_id)

            related_entities = self.get_entities_by_ids(related_entity_ids, limit=max(limit * 2, len(related_entity_ids)))
            base["matched_entities"] = list(entity_map.values())[:limit]
            base["related_entities"] = related_entities
            base["related_relations"] = relations
            self._update_thread_memory(thread_id, entity_ids)
            logger.info(
                "Graph context built with matched entities | entity_count=%s | related_entity_count=%s | relation_count=%s | entity_ids=%s",
                len(base["matched_entities"]),
                len(base["related_entities"]),
                len(base["related_relations"]),
                entity_ids,
            )

        instance_labels = _resolve_instance_labels(tokens, list(entity_map.values()))
        instance_map: OrderedDict[str, dict[str, Any]] = OrderedDict()
        instance_limit = min(limit, 3)
        for item in self.search_instances(tokens[:5], instance_labels, limit=instance_limit):
            instance_id = str(item.get("id") or "")
            if instance_id and instance_id not in instance_map:
                instance_map[instance_id] = item

        if instance_map:
            instance_ids = list(instance_map.keys())[:instance_limit]
            instance_relations = self.get_related_instance_relations(instance_ids, limit=12)
            related_instance_ids: list[str] = []
            seen_related_instance_ids: set[str] = set(instance_ids)
            for relation in instance_relations:
                for instance_id in [str(relation.get("from_id") or ""), str(relation.get("to_id") or "")]:
                    if not instance_id or instance_id in seen_related_instance_ids:
                        continue
                    seen_related_instance_ids.add(instance_id)
                    related_instance_ids.append(instance_id)

            base["matched_instances"] = list(instance_map.values())[:instance_limit]
            base["related_instances"] = self.get_instances_by_ids(
                related_instance_ids,
                limit=max(instance_limit * 2, len(related_instance_ids)),
            )
            base["related_instance_relations"] = instance_relations
            logger.info(
                "Graph context built with matched instances | instance_count=%s | related_instance_count=%s | instance_relation_count=%s | instance_ids=%s",
                len(base["matched_instances"]),
                len(base["related_instances"]),
                len(base["related_instance_relations"]),
                instance_ids,
            )

        if not entity_map:
            base["overview"] = self.get_graph_overview(limit=8)
        if not instance_map:
            base["instance_overview"] = self.get_instance_overview(limit=6)

        if not entity_map or not instance_map:
            logger.info(
                "Graph context built with overview fallback | ontology_stats=%s | instance_stats=%s",
                (base["overview"] or {}).get("stats", {}),
                (base["instance_overview"] or {}).get("stats", {}),
            )

        logger.info(
            "Graph context final snapshot | context=%s",
            _truncate_text(str(base), max_len=3000),
        )
        return base


neo4j_query_service = Neo4jQueryService()


def get_query_context(question: str, thread_id: str = "default-thread", limit: int = 5) -> dict[str, Any]:
    return neo4j_query_service.build_context(question=question, thread_id=thread_id, limit=limit)


def refresh_query_runtime() -> dict[str, Any]:
    return neo4j_query_service.refresh_runtime()
