"""本体建模编辑器数据访问层。"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from core.editor.models import (
    EditorBusinessTag,
    EditorEdgeConfig,
    EditorEntityCategory,
    EditorEntityTemplate,
    EditorModel,
    EditorNodeConfig,
    EditorPropertyCategory,
    EditorRelationCategory,
)


def _new_id() -> str:
    return str(uuid.uuid4())


def _sanitize_code_fragment(value: str) -> str:
    cleaned = re.sub(r"[^A-Z0-9]+", "_", value.strip().upper()).strip("_")
    return cleaned or uuid.uuid4().hex[:8].upper()


def _build_code(prefix: str, raw: str) -> str:
    return f"{prefix}_{_sanitize_code_fragment(raw)}"


def _build_fallback_id(prefix: str, raw: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", raw.strip().lower()).strip("_")
    if not base:
        base = uuid.uuid4().hex[:8]
    return f"{prefix}_{base[:42]}"


@dataclass(slots=True)
class EditorExportContext:
    model: EditorModel
    nodes: list[EditorNodeConfig]
    edges: list[EditorEdgeConfig]
    entity_categories: list[EditorEntityCategory]
    property_categories: list[EditorPropertyCategory]
    business_tags: list[EditorBusinessTag]
    relation_categories: list[EditorRelationCategory]


class EditorRepository:
    """Editor 仓库。"""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sf = session_factory

    def ensure_baseline_catalogs(self) -> None:
        """为新库补齐 editor 的基础分类与模板。"""
        baseline_categories = [
            {
                "id": "document",
                "code": "EC_DOCUMENT",
                "name_cn": "文档实体",
                "color": "#10B981",
                "sort_order": 10,
            },
            {
                "id": "participant",
                "code": "EC_PARTICIPANT",
                "name_cn": "参与者",
                "color": "#3B82F6",
                "sort_order": 20,
            },
            {
                "id": "concept",
                "code": "EC_CONCEPT",
                "name_cn": "业务概念",
                "color": "#F59E0B",
                "sort_order": 30,
            },
            {
                "id": "event",
                "code": "EC_EVENT",
                "name_cn": "事件阶段",
                "color": "#A855F7",
                "sort_order": 40,
            },
        ]
        baseline_templates = [
            {
                "id": "tpl_document",
                "code": "TPL_DOCUMENT",
                "name_cn": "文档 (Document)",
                "category_id": "document",
                "description": "采购订单 (PO)、发票 (Invoice)、合同等",
                "metadata_json": {
                    "colorClass": "bg-emerald-100 border-emerald-500 text-emerald-900",
                    "visColor": {
                        "background": "#d1fae5",
                        "border": "#10b981",
                        "highlight": {"background": "#a7f3d0", "border": "#059669"},
                    },
                },
            },
            {
                "id": "tpl_participant",
                "code": "TPL_PARTICIPANT",
                "name_cn": "参与者 (Participant)",
                "category_id": "participant",
                "description": "供应商、采购员、员工等",
                "metadata_json": {
                    "colorClass": "bg-blue-100 border-blue-500 text-blue-900",
                    "visColor": {
                        "background": "#dbeafe",
                        "border": "#3b82f6",
                        "highlight": {"background": "#bfdbfe", "border": "#2563eb"},
                    },
                },
            },
            {
                "id": "tpl_concept",
                "code": "TPL_CONCEPT",
                "name_cn": "概念 (Concept)",
                "category_id": "concept",
                "description": "品类、地点、部门等",
                "metadata_json": {
                    "colorClass": "bg-amber-100 border-amber-500 text-amber-900",
                    "visColor": {
                        "background": "#fef3c7",
                        "border": "#f59e0b",
                        "highlight": {"background": "#fde68a", "border": "#d97706"},
                    },
                },
            },
            {
                "id": "tpl_event",
                "code": "TPL_EVENT",
                "name_cn": "事件 (Event)",
                "category_id": "event",
                "description": "支付、交付、审批等",
                "metadata_json": {
                    "colorClass": "bg-purple-100 border-purple-500 text-purple-900",
                    "visColor": {
                        "background": "#f3e8ff",
                        "border": "#a855f7",
                        "highlight": {"background": "#e9d5ff", "border": "#9333ea"},
                    },
                },
            },
        ]

        for item in baseline_categories:
            self.upsert_entity_category(item)

        for item in baseline_templates:
            self.upsert_entity_template(item)

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def list_entity_categories(self) -> list[EditorEntityCategory]:
        with self._sf() as session:
            return list(
                session.scalars(
                    select(EditorEntityCategory)
                    .where(EditorEntityCategory.is_active.is_(True))
                    .order_by(EditorEntityCategory.sort_order, EditorEntityCategory.created_at)
                )
            )

    def upsert_entity_category(self, payload: dict[str, Any]) -> EditorEntityCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = str(payload["name_cn"]).strip()
        with self._sf() as session:
            entity = session.get(EditorEntityCategory, category_id)
            if entity is None:
                entity = EditorEntityCategory(
                    id=category_id,
                    code=str(payload.get("code") or _build_code("EC", name_cn)),
                    name_cn=name_cn,
                    description=payload.get("description"),
                    color=payload.get("color"),
                    icon=payload.get("icon"),
                    sort_order=int(payload.get("sort_order") or 0),
                    is_active=bool(payload.get("is_active", True)),
                )
                session.add(entity)
            else:
                entity.code = str(payload.get("code") or entity.code)
                entity.name_cn = name_cn
                entity.description = payload.get("description")
                entity.color = payload.get("color")
                entity.icon = payload.get("icon")
                entity.sort_order = int(payload.get("sort_order") or 0)
                entity.is_active = bool(payload.get("is_active", True))
            session.commit()
            session.refresh(entity)
            return entity

    def deactivate_entity_category(self, category_id: str) -> bool:
        with self._sf() as session:
            category = session.get(EditorEntityCategory, category_id)
            if category is None:
                return False

            template_count = session.scalar(
                select(EditorEntityTemplate)
                .where(
                    EditorEntityTemplate.category_id == category_id,
                    EditorEntityTemplate.is_active.is_(True),
                )
                .limit(1)
            )
            if template_count is not None:
                raise ValueError("CATEGORY_IN_USE")

            category.is_active = False
            session.commit()
            return True

    def list_property_categories(self) -> list[EditorPropertyCategory]:
        with self._sf() as session:
            return list(
                session.scalars(
                    select(EditorPropertyCategory)
                    .where(EditorPropertyCategory.is_active.is_(True))
                    .order_by(EditorPropertyCategory.sort_order, EditorPropertyCategory.created_at)
                )
            )

    def upsert_property_category(self, payload: dict[str, Any]) -> EditorPropertyCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = str(payload["name_cn"]).strip()
        with self._sf() as session:
            category = session.get(EditorPropertyCategory, category_id)
            if category is None:
                category = EditorPropertyCategory(
                    id=category_id,
                    code=str(payload.get("code") or _build_code("PC", name_cn)),
                    name_cn=name_cn,
                    color=payload.get("color"),
                    sort_order=int(payload.get("sort_order") or 0),
                    is_active=bool(payload.get("is_active", True)),
                )
                session.add(category)
            else:
                category.code = str(payload.get("code") or category.code)
                category.name_cn = name_cn
                category.color = payload.get("color")
                category.sort_order = int(payload.get("sort_order") or 0)
                category.is_active = bool(payload.get("is_active", True))
            session.commit()
            session.refresh(category)
            return category

    def deactivate_property_category(self, category_id: str) -> bool:
        with self._sf() as session:
            category = session.get(EditorPropertyCategory, category_id)
            if category is None:
                return False
            category.is_active = False
            session.commit()
            return True

    def list_business_tags(self) -> list[EditorBusinessTag]:
        with self._sf() as session:
            return list(
                session.scalars(
                    select(EditorBusinessTag)
                    .where(EditorBusinessTag.is_active.is_(True))
                    .order_by(EditorBusinessTag.created_at)
                )
            )

    def upsert_business_tag(self, payload: dict[str, Any]) -> EditorBusinessTag:
        tag_id = str(payload.get("id") or _new_id())
        name_cn = str(payload["name_cn"]).strip()
        with self._sf() as session:
            tag = session.get(EditorBusinessTag, tag_id)
            if tag is None:
                tag = EditorBusinessTag(
                    id=tag_id,
                    code=str(payload.get("code") or _build_code("BT", name_cn)),
                    name_cn=name_cn,
                    color=payload.get("color"),
                    icon=payload.get("icon"),
                    description=payload.get("description"),
                    is_active=bool(payload.get("is_active", True)),
                )
                session.add(tag)
            else:
                tag.code = str(payload.get("code") or tag.code)
                tag.name_cn = name_cn
                tag.color = payload.get("color")
                tag.icon = payload.get("icon")
                tag.description = payload.get("description")
                tag.is_active = bool(payload.get("is_active", True))
            session.commit()
            session.refresh(tag)
            return tag

    def deactivate_business_tag(self, tag_id: str) -> bool:
        with self._sf() as session:
            tag = session.get(EditorBusinessTag, tag_id)
            if tag is None:
                return False
            tag.is_active = False
            session.commit()
            return True

    def list_relation_categories(self) -> list[EditorRelationCategory]:
        with self._sf() as session:
            return list(
                session.scalars(
                    select(EditorRelationCategory).order_by(
                        EditorRelationCategory.sort_order,
                        EditorRelationCategory.created_at,
                    )
                )
            )

    def upsert_relation_category(self, payload: dict[str, Any]) -> EditorRelationCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = str(payload["name_cn"]).strip()
        with self._sf() as session:
            category = session.get(EditorRelationCategory, category_id)
            if category is None:
                category = EditorRelationCategory(
                    id=category_id,
                    code=str(payload.get("code") or _build_code("RC", name_cn)),
                    name_cn=name_cn,
                    description=payload.get("description"),
                    sort_order=int(payload.get("sort_order") or 0),
                )
                session.add(category)
            else:
                category.code = str(payload.get("code") or category.code)
                category.name_cn = name_cn
                category.description = payload.get("description")
                category.sort_order = int(payload.get("sort_order") or 0)
            session.commit()
            session.refresh(category)
            return category

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def list_entity_templates(self, skip: int = 0, limit: int = 100) -> list[EditorEntityTemplate]:
        with self._sf() as session:
            stmt: Select[tuple[EditorEntityTemplate]] = (
                select(EditorEntityTemplate)
                .where(EditorEntityTemplate.is_active.is_(True))
                .order_by(EditorEntityTemplate.created_at)
                .offset(skip)
                .limit(limit)
            )
            return list(session.scalars(stmt))

    def upsert_entity_template(self, payload: dict[str, Any]) -> EditorEntityTemplate:
        template_id = str(payload.get("id") or _new_id())
        name_cn = str(payload["name_cn"]).strip()
        with self._sf() as session:
            template = session.get(EditorEntityTemplate, template_id)
            if template is None:
                template = EditorEntityTemplate(
                    id=template_id,
                    code=str(payload.get("code") or _build_code("TPL", name_cn)),
                    name_cn=name_cn,
                    category_id=str(payload["category_id"]),
                    description=payload.get("description"),
                    metadata_col=payload.get("metadata_json") or {},
                    is_active=True,
                )
                session.add(template)
            else:
                template.code = str(payload.get("code") or template.code)
                template.name_cn = name_cn
                template.category_id = str(payload["category_id"])
                template.description = payload.get("description")
                template.metadata_col = payload.get("metadata_json") or {}
            session.commit()
            session.refresh(template)
            return template

    def deactivate_entity_template(self, template_id: str) -> bool:
        with self._sf() as session:
            template = session.get(EditorEntityTemplate, template_id)
            if template is None:
                return False
            template.is_active = False
            session.commit()
            return True

    # ------------------------------------------------------------------
    # Model snapshots
    # ------------------------------------------------------------------

    def list_models(self, skip: int = 0, limit: int = 10) -> list[EditorModel]:
        with self._sf() as session:
            return list(
                session.scalars(
                    select(EditorModel)
                    .order_by(EditorModel.save_time.desc(), EditorModel.id.desc())
                    .offset(skip)
                    .limit(limit)
                )
            )

    def get_model(self, model_id: str) -> EditorModel | None:
        with self._sf() as session:
            return session.get(EditorModel, model_id)

    def get_model_detail(
        self, model_id: str
    ) -> tuple[EditorModel | None, list[EditorNodeConfig], list[EditorEdgeConfig]]:
        with self._sf() as session:
            model = session.get(EditorModel, model_id)
            if model is None:
                return None, [], []
            nodes = list(
                session.scalars(
                    select(EditorNodeConfig)
                    .where(EditorNodeConfig.model_id == model_id)
                    .order_by(EditorNodeConfig.created_at, EditorNodeConfig.id)
                )
            )
            edges = list(
                session.scalars(
                    select(EditorEdgeConfig)
                    .where(EditorEdgeConfig.model_id == model_id)
                    .order_by(EditorEdgeConfig.created_at, EditorEdgeConfig.id)
                )
            )
            return model, nodes, edges

    def create_model_snapshot(self, payload: dict[str, Any]) -> EditorModel:
        with self._sf() as session:
            model = EditorModel(
                id=_new_id(),
                code=str(payload["code"]),
                name=str(payload["name"]),
                status=str(payload.get("status") or "DRAFT"),
                description=payload.get("description"),
                metadata_col=payload.get("metadata_json") or {},
            )
            session.add(model)
            session.flush()

            node_id_map: dict[str, str] = {}
            for node_payload in payload.get("nodes", []):
                node_id = _new_id()
                source_id = str(node_payload.get("id") or node_id)
                node_id_map[source_id] = node_id
                session.add(
                    EditorNodeConfig(
                        id=node_id,
                        model_id=model.id,
                        entity_template_id=node_payload.get("entity_template_id"),
                        node_name=node_payload.get("node_name"),
                        display_name=node_payload.get("display_name"),
                        style_config=node_payload.get("style_config") or {},
                        metadata_col=node_payload.get("metadata_json") or {},
                    )
                )

            for edge_payload in payload.get("edges", []):
                source_id = str(edge_payload["source_node_config_id"])
                target_id = str(edge_payload["target_node_config_id"])
                session.add(
                    EditorEdgeConfig(
                        id=_new_id(),
                        model_id=model.id,
                        relation_template_id=edge_payload.get("relation_template_id"),
                        source_node_config_id=node_id_map.get(source_id, source_id),
                        target_node_config_id=node_id_map.get(target_id, target_id),
                        edge_name=edge_payload.get("edge_name"),
                        style_config=edge_payload.get("style_config") or {},
                        property_values=edge_payload.get("property_values") or {},
                        metadata_col=edge_payload.get("metadata_json") or {},
                    )
                )

            self._trim_model_history(session, keep=10)
            session.commit()
            session.refresh(model)
            return model

    def create_imported_model(self, payload: dict[str, Any]) -> EditorModel:
        with self._sf() as session:
            self._sync_import_metadata(session, payload.get("metadata"))

            model = EditorModel(
                id=_new_id(),
                code=str(payload.get("code") or f"import-{uuid.uuid4().hex[:8]}"),
                name=str(payload.get("name") or f"导入模型-{uuid.uuid4().hex[:8]}"),
                status=str(payload.get("status") or "DRAFT"),
                metadata_col={"imported": True},
            )
            session.add(model)
            session.flush()

            entity_category_name_to_id = {
                item.name_cn: item.id
                for item in session.scalars(
                    select(EditorEntityCategory).where(EditorEntityCategory.is_active.is_(True))
                )
            }
            property_category_name_to_id = {
                item.name_cn: item.id
                for item in session.scalars(
                    select(EditorPropertyCategory).where(EditorPropertyCategory.is_active.is_(True))
                )
            }
            business_tag_name_to_id = {
                item.name_cn: item.id
                for item in session.scalars(
                    select(EditorBusinessTag).where(EditorBusinessTag.is_active.is_(True))
                )
            }
            relation_category_name_to_id = {
                item.name_cn: item.id for item in session.scalars(select(EditorRelationCategory))
            }

            node_id_map: dict[str, str] = {}
            for node_payload in payload.get("nodes", []):
                node_id = _new_id()
                source_id = str(node_payload.get("id") or node_id)
                node_id_map[source_id] = node_id
                session.add(
                    EditorNodeConfig(
                        id=node_id,
                        model_id=model.id,
                        node_name=str(node_payload.get("label") or ""),
                        display_name=str(node_payload.get("label") or ""),
                        style_config={
                            key: node_payload[key]
                            for key in ("x", "y")
                            if node_payload.get(key) is not None
                        },
                        metadata_col={
                            "type": self._normalize_entity_category_id(
                                node_payload.get("type") or node_payload.get("entity_category"),
                                entity_category_name_to_id,
                            ),
                            "description": str(node_payload.get("description") or ""),
                            "properties": self._normalize_import_properties(
                                node_payload.get("properties") or [],
                                property_category_name_to_id,
                                business_tag_name_to_id,
                            ),
                        },
                    )
                )

            for edge_payload in payload.get("edges", []):
                source_id = str(edge_payload["from_id"])
                target_id = str(edge_payload["to_id"])
                relation_tags = edge_payload.get("relation_tag_ids") or edge_payload.get("relation_tags")
                session.add(
                    EditorEdgeConfig(
                        id=_new_id(),
                        model_id=model.id,
                        source_node_config_id=node_id_map.get(source_id, source_id),
                        target_node_config_id=node_id_map.get(target_id, target_id),
                        edge_name=str(edge_payload.get("label") or "新关系"),
                        style_config={
                            "arrows": edge_payload.get("arrows") or "to",
                            "dashes": bool(edge_payload.get("dashes")),
                        },
                        property_values={},
                        metadata_col={
                            "relationTagIds": self._normalize_relation_tag_ids(
                                relation_tags or ([edge_payload.get("label")] if edge_payload.get("label") else []),
                                business_tag_name_to_id,
                            ),
                            "relationCategoryId": self._normalize_relation_category_id(
                                edge_payload.get("relation_category_id")
                                or edge_payload.get("relation_category"),
                                relation_category_name_to_id,
                            ),
                        },
                    )
                )

            self._trim_model_history(session, keep=10)
            session.commit()
            session.refresh(model)
            return model

    def update_model_publication(
        self,
        model_id: str,
        *,
        target: str,
        filename: str,
        export_format: str,
        generated_cypher: str | None = None,
    ) -> EditorModel | None:
        with self._sf() as session:
            model = session.get(EditorModel, model_id)
            if model is None:
                return None
            metadata = dict(model.metadata_col or {})
            metadata["publish_target"] = target
            metadata["publish_filename"] = filename
            metadata["export_format"] = export_format
            if generated_cypher is not None:
                metadata["generated_cypher"] = generated_cypher
            model.metadata_col = metadata
            model.status = "PUBLISHED"
            session.commit()
            session.refresh(model)
            return model

    def get_export_context(self, model_id: str) -> EditorExportContext | None:
        with self._sf() as session:
            model = session.get(EditorModel, model_id)
            if model is None:
                return None

            nodes = list(
                session.scalars(
                    select(EditorNodeConfig)
                    .where(EditorNodeConfig.model_id == model_id)
                    .order_by(EditorNodeConfig.created_at, EditorNodeConfig.id)
                )
            )
            edges = list(
                session.scalars(
                    select(EditorEdgeConfig)
                    .where(EditorEdgeConfig.model_id == model_id)
                    .order_by(EditorEdgeConfig.created_at, EditorEdgeConfig.id)
                )
            )
            entity_categories = list(
                session.scalars(
                    select(EditorEntityCategory)
                    .where(EditorEntityCategory.is_active.is_(True))
                    .order_by(EditorEntityCategory.sort_order, EditorEntityCategory.created_at)
                )
            )
            property_categories = list(
                session.scalars(
                    select(EditorPropertyCategory)
                    .where(EditorPropertyCategory.is_active.is_(True))
                    .order_by(EditorPropertyCategory.sort_order, EditorPropertyCategory.created_at)
                )
            )
            business_tags = list(
                session.scalars(
                    select(EditorBusinessTag)
                    .where(EditorBusinessTag.is_active.is_(True))
                    .order_by(EditorBusinessTag.created_at)
                )
            )
            relation_categories = list(
                session.scalars(
                    select(EditorRelationCategory).order_by(
                        EditorRelationCategory.sort_order, EditorRelationCategory.created_at
                    )
                )
            )
            return EditorExportContext(
                model=model,
                nodes=nodes,
                edges=edges,
                entity_categories=entity_categories,
                property_categories=property_categories,
                business_tags=business_tags,
                relation_categories=relation_categories,
            )

    # ------------------------------------------------------------------
    # Import helpers
    # ------------------------------------------------------------------

    def _sync_import_metadata(self, session: Session, metadata: Any) -> None:
        if not metadata:
            return

        self._upsert_metadata_items(
            session,
            EditorEntityCategory,
            list(metadata.get("entity_categories") or []),
            id_prefix="entity",
            payload_builder=lambda item: {
                "code": item.get("code") or _build_code("EC", str(item.get("name_cn") or item.get("id") or "")),
                "name_cn": item.get("name_cn") or "未命名分类",
                "description": item.get("description"),
                "color": item.get("color"),
                "icon": item.get("icon"),
                "sort_order": int(item.get("sort_order") or 0),
                "is_active": bool(item.get("is_active", True)),
            },
        )
        self._upsert_metadata_items(
            session,
            EditorPropertyCategory,
            list(metadata.get("property_categories") or []),
            id_prefix="property",
            payload_builder=lambda item: {
                "code": item.get("code") or _build_code("PC", str(item.get("name_cn") or item.get("id") or "")),
                "name_cn": item.get("name_cn") or "未命名属性分类",
                "color": item.get("color"),
                "sort_order": int(item.get("sort_order") or 0),
                "is_active": bool(item.get("is_active", True)),
            },
        )
        self._upsert_metadata_items(
            session,
            EditorBusinessTag,
            list(metadata.get("business_tags") or []),
            id_prefix="tag",
            payload_builder=lambda item: {
                "code": item.get("code") or _build_code("BT", str(item.get("name_cn") or item.get("id") or "")),
                "name_cn": item.get("name_cn") or "未命名标签",
                "color": item.get("color"),
                "icon": item.get("icon"),
                "description": item.get("description"),
                "is_active": bool(item.get("is_active", True)),
            },
        )
        self._upsert_metadata_items(
            session,
            EditorRelationCategory,
            list(metadata.get("relation_categories") or []),
            id_prefix="relation",
            payload_builder=lambda item: {
                "code": item.get("code") or _build_code("RC", str(item.get("name_cn") or item.get("id") or "")),
                "name_cn": item.get("name_cn") or "未命名关系分类",
                "description": item.get("description"),
                "sort_order": int(item.get("sort_order") or 0),
            },
        )
        session.flush()

    def _upsert_metadata_items(
        self,
        session: Session,
        model_cls: type[Any],
        items: list[dict[str, Any]],
        *,
        id_prefix: str,
        payload_builder: Any,
    ) -> None:
        for item in items:
            if not isinstance(item, dict):
                continue
            item_id = str(item.get("id") or _build_fallback_id(id_prefix, str(item.get("code") or item.get("name_cn") or "")))
            payload = payload_builder(item)
            entity = session.get(model_cls, item_id)
            if entity is None:
                session.add(model_cls(id=item_id, **payload))
                continue
            for key, value in payload.items():
                setattr(entity, key, value)

    def _normalize_import_properties(
        self,
        raw_properties: Any,
        property_category_name_to_id: dict[str, str],
        business_tag_name_to_id: dict[str, str],
    ) -> list[dict[str, Any]]:
        if not isinstance(raw_properties, list):
            return []

        normalized_properties: list[dict[str, Any]] = []
        for prop in raw_properties:
            if not isinstance(prop, dict):
                continue
            normalized = dict(prop)

            category_id = normalized.pop("categoryId", None)
            if isinstance(category_id, str) and category_id:
                normalized["categoryId"] = property_category_name_to_id.get(category_id, category_id)
            else:
                category_name = normalized.pop("category", None)
                if isinstance(category_name, str) and category_name:
                    normalized["categoryId"] = property_category_name_to_id.get(category_name, category_name)

            tag_ids = normalized.pop("tagIds", None)
            if isinstance(tag_ids, list):
                normalized["tagIds"] = self._normalize_relation_tag_ids(tag_ids, business_tag_name_to_id)
            else:
                tag_names = normalized.pop("tags", None)
                if isinstance(tag_names, list):
                    normalized["tagIds"] = self._normalize_relation_tag_ids(tag_names, business_tag_name_to_id)

            normalized_properties.append(normalized)
        return normalized_properties

    def _normalize_relation_tag_ids(
        self, values: Any, business_tag_name_to_id: dict[str, str]
    ) -> list[str]:
        if not isinstance(values, list):
            return []
        normalized = [
            business_tag_name_to_id.get(str(value), str(value))
            for value in values
            if str(value).strip()
        ]
        return list(dict.fromkeys(normalized))

    def _normalize_relation_category_id(
        self, raw_value: Any, relation_category_name_to_id: dict[str, str]
    ) -> str | None:
        if not isinstance(raw_value, str) or not raw_value.strip():
            return None
        return relation_category_name_to_id.get(raw_value, raw_value)

    def _normalize_entity_category_id(
        self, raw_value: Any, entity_category_name_to_id: dict[str, str]
    ) -> str:
        if not isinstance(raw_value, str) or not raw_value.strip():
            return "concept"
        return entity_category_name_to_id.get(raw_value, raw_value)

    # ------------------------------------------------------------------
    # History maintenance
    # ------------------------------------------------------------------

    def _trim_model_history(self, session: Session, keep: int) -> None:
        old_models = list(
            session.scalars(
                select(EditorModel)
                .order_by(EditorModel.save_time.desc(), EditorModel.id.desc())
                .offset(keep)
            )
        )
        for model in old_models:
            session.query(EditorNodeConfig).filter(EditorNodeConfig.model_id == model.id).delete()
            session.query(EditorEdgeConfig).filter(EditorEdgeConfig.model_id == model.id).delete()
            session.delete(model)
