"""本体建模编辑器数据访问层。"""

from __future__ import annotations

import hashlib
import json
import re
import uuid
from typing import Any

from sqlalchemy import or_, select, update
from sqlalchemy.orm import Session, sessionmaker

from core.editor.models import (
    EditorBusinessProcess,
    EditorDomain,
    EditorDraft,
    EditorEntity,
    EditorEntityCategory,
    EditorProcessActivity,
    EditorProperty,
    EditorPropertyCategory,
    EditorPropertyType,
    EditorPublishRecord,
    EditorRelation,
    EditorRelationCategory,
    EditorRelationType,
    EditorRuleCategory,
    EditorSourceMetadata,
    EditorTag,
    EditorTagRelation,
    EditorVersion,
    EditorWorkspace,
)

DEFAULT_DOMAIN_ID = "domain_procurement"
DEFAULT_DOMAIN_CODE = "DOM_PROCUREMENT"
DEFAULT_WORKSPACE_ID = "workspace_procurement_ontology"
DEFAULT_WORKSPACE_CODE = "WS_PROCUREMENT_ONTOLOGY"
DEFAULT_WORKSPACE_NAME = "采购本体建模"


def _new_id() -> str:
    return uuid.uuid4().hex


def _truncate_text(value: str, max_length: int) -> str:
    return value[:max_length] if len(value) > max_length else value


def _sanitize_upper(value: str, fallback: str = "ITEM") -> str:
    cleaned = re.sub(r"[^A-Z0-9]+", "_", value.strip().upper()).strip("_")
    return cleaned or fallback


def _lower_camel(value: str, fallback: str = "item") -> str:
    parts = [part for part in re.split(r"[^A-Za-z0-9]+", value) if part]
    if not parts:
        return fallback
    head = parts[0][:1].lower() + parts[0][1:]
    tail = "".join(part[:1].upper() + part[1:] for part in parts[1:])
    normalized = f"{head}{tail}"
    return re.sub(r"[^A-Za-z0-9]", "", normalized) or fallback


def _stable_suffix(scope: str, length: int = 6) -> str:
    return hashlib.sha1(scope.encode("utf-8")).hexdigest()[:length].upper()


def _build_code(prefix: str, raw: str, fallback: str | None = None, *, max_length: int = 30) -> str:
    return _truncate_text(f"{prefix}_{_sanitize_upper(raw, fallback or prefix)}", max_length)


def _build_scoped_code(
    prefix: str,
    raw: str,
    scope: str,
    *,
    fallback: str,
    max_length: int = 30,
) -> str:
    suffix = _stable_suffix(scope)
    body_length = max(max_length - len(prefix) - len(suffix) - 2, 1)
    body = _truncate_text(_sanitize_upper(raw, fallback), body_length)
    return f"{prefix}_{body}_{suffix}"


def _build_property_code(entity_ref_id: str, raw: str, fallback: str) -> str:
    suffix = _stable_suffix(f"{entity_ref_id}:{fallback}")
    body_length = max(30 - len("PROP") - len(suffix) - 2, 1)
    body = _truncate_text(_lower_camel(raw, fallback), body_length)
    return f"PROP_{body}_{suffix}"


def _build_relation_code(source_name: str, rel_code: str, target_name: str, fallback: str) -> str:
    base = "_".join(
        [
            _sanitize_upper(source_name, "SOURCE"),
            _sanitize_upper(rel_code, "RELATED_TO"),
            _sanitize_upper(target_name, "TARGET"),
        ]
    )
    suffix = _stable_suffix(fallback, length=8)
    body_length = max(400 - len(suffix) - 1, 1)
    return f"{_truncate_text(base or fallback, body_length)}_{suffix}"


def _checksum(payload: dict[str, Any]) -> str:
    encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _bool_to_flag(value: Any, default: str = "N") -> str:
    if value is None:
        return default
    if isinstance(value, str):
        normalized = value.strip().upper()
        if normalized in {"Y", "N"}:
            return normalized
    return "Y" if bool(value) else "N"


def _as_bool(enabled_flag: str | None, delete_flag: str = "N") -> bool:
    return delete_flag != "Y" and (enabled_flag or "Y") == "Y"


def _ensure_text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text or default


class EditorRepository:
    """Editor 仓库。"""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._sf = session_factory

    # ------------------------------------------------------------------
    # Baseline
    # ------------------------------------------------------------------

    def ensure_baseline_catalogs(self) -> None:
        with self._sf() as session:
            self._ensure_defaults(session)
            session.commit()

    def _ensure_defaults(self, session: Session) -> None:
        self._upsert_baseline_domain(session)
        self._upsert_baseline_workspace(session)
        self._upsert_baseline_entity_categories(session)
        self._upsert_baseline_property_categories(session)
        self._upsert_baseline_property_types(session)
        self._upsert_baseline_relation_categories(session)
        self._upsert_baseline_relation_types(session)
        self._upsert_baseline_rule_category(session)
        self._upsert_baseline_entities(session)

    def _upsert_baseline_domain(self, session: Session) -> None:
        row = session.get(EditorDomain, DEFAULT_DOMAIN_ID)
        if row is None:
            row = EditorDomain(
                id=DEFAULT_DOMAIN_ID,
                code=DEFAULT_DOMAIN_CODE,
                name_cn="采购域",
                name_en="ProcurementDomain",
                description="本体建模编辑器默认业务域",
            )
            session.add(row)
            return

        row.code = DEFAULT_DOMAIN_CODE
        row.name_cn = "采购域"
        row.name_en = "ProcurementDomain"
        row.description = "本体建模编辑器默认业务域"
        row.enabled_flag = "Y"
        row.delete_flag = "N"

    def _upsert_baseline_workspace(self, session: Session) -> None:
        row = session.get(EditorWorkspace, DEFAULT_WORKSPACE_ID)
        if row is None:
            row = EditorWorkspace(
                id=DEFAULT_WORKSPACE_ID,
                code=DEFAULT_WORKSPACE_CODE,
                name=DEFAULT_WORKSPACE_NAME,
                description="默认本体建模工作区",
                domain_code=DEFAULT_DOMAIN_CODE,
                status="ACTIVE",
            )
            session.add(row)
            return

        row.code = DEFAULT_WORKSPACE_CODE
        row.name = DEFAULT_WORKSPACE_NAME
        row.description = "默认本体建模工作区"
        row.domain_code = DEFAULT_DOMAIN_CODE
        row.status = "ACTIVE"
        row.delete_flag = "N"

    def _upsert_baseline_entity_categories(self, session: Session) -> None:
        items = [
            {
                "id": "document",
                "code": "ETN_CAT_DOCUMENT",
                "name_cn": "文档实体",
                "name_en": "Document",
                "description": "采购订单、发票、合同等文档型实体",
                "color": "#10B981",
                "sort_order": 10,
            },
            {
                "id": "participant",
                "code": "ETN_CAT_PARTICIPANT",
                "name_cn": "参与者",
                "name_en": "Participant",
                "description": "供应商、员工、组织等参与者实体",
                "color": "#3B82F6",
                "sort_order": 20,
            },
            {
                "id": "concept",
                "code": "ETN_CAT_CONCEPT",
                "name_cn": "业务概念",
                "name_en": "Concept",
                "description": "品类、地点、部门等业务概念实体",
                "color": "#F59E0B",
                "sort_order": 30,
            },
            {
                "id": "event",
                "code": "ETN_CAT_EVENT",
                "name_cn": "事件阶段",
                "name_en": "Event",
                "description": "支付、交付、审批等事件或阶段实体",
                "color": "#A855F7",
                "sort_order": 40,
            },
        ]
        for item in items:
            row = session.get(EditorEntityCategory, item["id"])
            if row is None:
                row = EditorEntityCategory(**item)
                session.add(row)
                continue

            row.code = item["code"]
            row.name_cn = item["name_cn"]
            row.name_en = item["name_en"]
            row.description = item["description"]
            row.color = item["color"]
            row.sort_order = item["sort_order"]
            row.enabled_flag = "Y"
            row.delete_flag = "N"

    def _upsert_baseline_property_categories(self, session: Session) -> None:
        items = [
            {
                "id": "prop_data",
                "code": "PROP_CAT_DATA",
                "name_cn": "数据属性",
                "name_en": "DataProperty",
                "category_type": "DATA",
                "description": "实体自身可持有的标量属性",
                "color": "#64748B",
                "sort_order": 10,
            },
            {
                "id": "prop_object",
                "code": "PROP_CAT_OBJECT",
                "name_cn": "对象属性",
                "name_en": "ObjectProperty",
                "category_type": "OBJECT",
                "description": "用于实体之间引用和关联的属性",
                "color": "#06B6D4",
                "sort_order": 20,
            },
        ]
        for item in items:
            row = session.get(EditorPropertyCategory, item["id"])
            if row is None:
                row = EditorPropertyCategory(**item)
                session.add(row)
                continue

            row.code = item["code"]
            row.name_cn = item["name_cn"]
            row.name_en = item["name_en"]
            row.category_type = item["category_type"]
            row.description = item["description"]
            row.color = item["color"]
            row.sort_order = item["sort_order"]
            row.enabled_flag = "Y"
            row.delete_flag = "N"

    def _upsert_baseline_property_types(self, session: Session) -> None:
        items = [
            ("prop_type_string", "PROP_TYPE_STRING", "字符串", "String", "PROP_CAT_DATA"),
            ("prop_type_number", "PROP_TYPE_NUMBER", "数值", "Number", "PROP_CAT_DATA"),
            ("prop_type_boolean", "PROP_TYPE_BOOLEAN", "布尔", "Boolean", "PROP_CAT_DATA"),
            ("prop_type_date", "PROP_TYPE_DATE", "日期", "Date", "PROP_CAT_DATA"),
            ("prop_type_datetime", "PROP_TYPE_DATETIME", "日期时间", "DateTime", "PROP_CAT_DATA"),
            ("prop_type_enum", "PROP_TYPE_ENUM", "枚举", "Enum", "PROP_CAT_DATA"),
            ("prop_type_json", "PROP_TYPE_JSON", "结构化数据", "Json", "PROP_CAT_DATA"),
            ("prop_type_reference", "PROP_TYPE_REFERENCE", "引用", "Reference", "PROP_CAT_OBJECT"),
        ]
        for row_id, code, name_cn, name_en, prop_cat_code in items:
            row = session.get(EditorPropertyType, row_id)
            if row is None:
                row = EditorPropertyType(
                    id=row_id,
                    prop_cat_code=prop_cat_code,
                    code=code,
                    name_cn=name_cn,
                    name_en=name_en,
                    description=f"{name_cn}属性类型",
                )
                session.add(row)
                continue

            row.prop_cat_code = prop_cat_code
            row.code = code
            row.name_cn = name_cn
            row.name_en = name_en
            row.description = f"{name_cn}属性类型"
            row.enabled_flag = "Y"
            row.delete_flag = "N"

    def _upsert_baseline_relation_categories(self, session: Session) -> None:
        items = [
            ("rel_hierarchy", "REL_CAT_HIERARCHY", "层级", "Hierarchy", "层级关系", 10),
            ("rel_flow", "REL_CAT_FLOW", "流转", "Flow", "业务流转关系", 20),
            ("rel_participant", "REL_CAT_PARTICIPANT", "参与", "Participant", "参与关系", 30),
            ("rel_event", "REL_CAT_EVENT", "事件", "Event", "事件关系", 40),
            ("rel_mapping", "REL_CAT_MAPPING", "映射", "Mapping", "映射关系", 50),
        ]
        for row_id, code, name_cn, name_en, description, sort_order in items:
            row = session.get(EditorRelationCategory, row_id)
            if row is None:
                row = EditorRelationCategory(
                    id=row_id,
                    code=code,
                    name_cn=name_cn,
                    name_en=name_en,
                    description=description,
                    sort_order=sort_order,
                )
                session.add(row)
                continue

            row.code = code
            row.name_cn = name_cn
            row.name_en = name_en
            row.description = description
            row.sort_order = sort_order
            row.enabled_flag = "Y"
            row.delete_flag = "N"

    def _upsert_baseline_relation_types(self, session: Session) -> None:
        row = session.get(EditorRelationType, "rel_type_related_to")
        if row is None:
            row = EditorRelationType(
                id="rel_type_related_to",
                rel_cat_code="REL_CAT_MAPPING",
                code="REL_TYPE_RELATED_TO",
                name_cn="关联",
                name_en="relatedTo",
                description="默认关联关系类型",
                is_transitive="N",
                is_symmetric="N",
                cardinality="N:N",
            )
            session.add(row)
            return

        row.rel_cat_code = "REL_CAT_MAPPING"
        row.code = "REL_TYPE_RELATED_TO"
        row.name_cn = "关联"
        row.name_en = "relatedTo"
        row.description = "默认关联关系类型"
        row.is_transitive = "N"
        row.is_symmetric = "N"
        row.cardinality = "N:N"
        row.enabled_flag = "Y"
        row.delete_flag = "N"

    def _upsert_baseline_rule_category(self, session: Session) -> None:
        row = session.get(EditorRuleCategory, "rule_integrity")
        if row is None:
            row = EditorRuleCategory(
                id="rule_integrity",
                code="RULE_CAT_INTEGRITY",
                name_cn="完整性规则",
                name_en="IntegrityRule",
                description="完整性和参照规则分类",
            )
            session.add(row)
            return

        row.code = "RULE_CAT_INTEGRITY"
        row.name_cn = "完整性规则"
        row.name_en = "IntegrityRule"
        row.description = "完整性和参照规则分类"
        row.enabled_flag = "Y"
        row.delete_flag = "N"

    def _upsert_baseline_entities(self, session: Session) -> None:
        items = [
            ("tpl_document", "ENT_DOCUMENT", "文档 (Document)", "document", "采购订单、发票、合同等"),
            ("tpl_participant", "ENT_PARTICIPANT", "参与者 (Participant)", "participant", "供应商、采购员、员工等"),
            ("tpl_concept", "ENT_CONCEPT", "概念 (Concept)", "concept", "品类、地点、部门等"),
            ("tpl_event", "ENT_EVENT", "事件 (Event)", "event", "支付、交付、审批等"),
        ]
        category_code_by_id = {
            item.id: item.code
            for item in session.scalars(
                select(EditorEntityCategory).where(EditorEntityCategory.delete_flag == "N")
            )
        }
        for row_id, code, name_cn, category_id, description in items:
            row = session.get(EditorEntity, row_id)
            if row is None:
                row = EditorEntity(
                    id=row_id,
                    dom_code=DEFAULT_DOMAIN_CODE,
                    ent_cat_code=category_code_by_id.get(category_id, "ETN_CAT_CONCEPT"),
                    code=code,
                    name_cn=name_cn,
                    name_en=None,
                    description=description,
                    source_metadata_table_name="",
                )
                session.add(row)
                continue

            row.dom_code = DEFAULT_DOMAIN_CODE
            row.ent_cat_code = category_code_by_id.get(category_id, "ETN_CAT_CONCEPT")
            row.code = code
            row.name_cn = name_cn
            row.description = description
            row.source_metadata_table_name = ""
            row.enabled_flag = "Y"
            row.delete_flag = "N"

    # ------------------------------------------------------------------
    # Catalogs
    # ------------------------------------------------------------------

    def list_entity_categories(self) -> list[EditorEntityCategory]:
        with self._sf() as session:
            stmt = (
                select(EditorEntityCategory)
                .where(
                    EditorEntityCategory.delete_flag == "N",
                    EditorEntityCategory.enabled_flag == "Y",
                )
                .order_by(EditorEntityCategory.sort_order, EditorEntityCategory.creation_date)
            )
            return list(session.scalars(stmt))

    def list_domains(self) -> list[EditorDomain]:
        with self._sf() as session:
            stmt = (
                select(EditorDomain)
                .where(
                    EditorDomain.delete_flag == "N",
                    EditorDomain.enabled_flag == "Y",
                )
                .order_by(EditorDomain.creation_date, EditorDomain.name_cn)
            )
            return list(session.scalars(stmt))

    def upsert_entity_category(self, payload: dict[str, Any]) -> EditorEntityCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = _ensure_text(payload.get("name_cn"), "未命名分类")
        provided_code = _ensure_text(payload.get("code"))
        with self._sf() as session:
            lookup_conditions = [EditorEntityCategory.id == category_id]
            if provided_code:
                lookup_conditions.append(EditorEntityCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorEntityCategory.name_cn == name_cn)
            row = session.scalar(select(EditorEntityCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorEntityCategory(
                    id=category_id,
                    code=provided_code or _build_code("ETN_CAT", name_cn),
                    name_cn=name_cn,
                    name_en=payload.get("name_en"),
                    description=_ensure_text(payload.get("description"), f"{name_cn}分类"),
                    color=payload.get("color"),
                    icon=payload.get("icon"),
                    sort_order=int(payload.get("sort_order") or 0),
                    enabled_flag=_bool_to_flag(payload.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn
                row.name_en = payload.get("name_en")
                row.description = _ensure_text(payload.get("description"), row.description)
                row.color = payload.get("color")
                row.icon = payload.get("icon")
                row.sort_order = int(payload.get("sort_order") or 0)
                row.enabled_flag = _bool_to_flag(payload.get("is_active"), row.enabled_flag)
                row.delete_flag = "N"
            session.commit()
            session.refresh(row)
            return row

    def deactivate_entity_category(self, category_id: str) -> bool:
        with self._sf() as session:
            row = session.get(EditorEntityCategory, category_id)
            if row is None:
                return False

            in_use = session.scalar(
                select(EditorEntity.id)
                .where(
                    EditorEntity.delete_flag == "N",
                    EditorEntity.ent_cat_code == row.code,
                )
                .limit(1)
            )
            if in_use is not None:
                raise ValueError("CATEGORY_IN_USE")

            row.delete_flag = "Y"
            session.commit()
            return True

    def list_property_categories(self) -> list[EditorPropertyCategory]:
        with self._sf() as session:
            stmt = (
                select(EditorPropertyCategory)
                .where(
                    EditorPropertyCategory.delete_flag == "N",
                    EditorPropertyCategory.enabled_flag == "Y",
                )
                .order_by(EditorPropertyCategory.sort_order, EditorPropertyCategory.creation_date)
            )
            return list(session.scalars(stmt))

    def list_property_types(self) -> list[EditorPropertyType]:
        with self._sf() as session:
            stmt = (
                select(EditorPropertyType)
                .where(
                    EditorPropertyType.delete_flag == "N",
                    EditorPropertyType.enabled_flag == "Y",
                )
                .order_by(EditorPropertyType.prop_cat_code, EditorPropertyType.creation_date, EditorPropertyType.name_cn)
            )
            return list(session.scalars(stmt))

    def upsert_property_category(self, payload: dict[str, Any]) -> EditorPropertyCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = _ensure_text(payload.get("name_cn"), "未命名属性分类")
        provided_code = _ensure_text(payload.get("code"))
        with self._sf() as session:
            lookup_conditions = [EditorPropertyCategory.id == category_id]
            if provided_code:
                lookup_conditions.append(EditorPropertyCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorPropertyCategory.name_cn == name_cn)
            row = session.scalar(select(EditorPropertyCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorPropertyCategory(
                    id=category_id,
                    code=provided_code or _build_code("PROP_CAT", name_cn),
                    name_cn=name_cn,
                    name_en=payload.get("name_en"),
                    category_type=_ensure_text(payload.get("category_type"), "DATA"),
                    description=_ensure_text(payload.get("description"), f"{name_cn}属性分类"),
                    color=payload.get("color"),
                    sort_order=int(payload.get("sort_order") or 0),
                    enabled_flag=_bool_to_flag(payload.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn
                row.name_en = payload.get("name_en")
                row.category_type = _ensure_text(payload.get("category_type"), row.category_type)
                row.description = _ensure_text(payload.get("description"), row.description)
                row.color = payload.get("color")
                row.sort_order = int(payload.get("sort_order") or 0)
                row.enabled_flag = _bool_to_flag(payload.get("is_active"), row.enabled_flag)
                row.delete_flag = "N"
            session.commit()
            session.refresh(row)
            return row

    def deactivate_property_category(self, category_id: str) -> bool:
        with self._sf() as session:
            row = session.get(EditorPropertyCategory, category_id)
            if row is None:
                return False
            row.delete_flag = "Y"
            session.commit()
            return True

    def list_business_tags(self) -> list[EditorTag]:
        with self._sf() as session:
            stmt = (
                select(EditorTag)
                .where(EditorTag.delete_flag == "N")
                .order_by(EditorTag.creation_date)
            )
            return list(session.scalars(stmt))

    def upsert_business_tag(self, payload: dict[str, Any]) -> EditorTag:
        tag_id = str(payload.get("id") or _new_id())
        name_cn = _ensure_text(payload.get("name_cn"), "未命名标签")
        provided_code = _ensure_text(payload.get("code"))
        with self._sf() as session:
            lookup_conditions = [EditorTag.id == tag_id]
            if provided_code:
                lookup_conditions.append(EditorTag.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorTag.name == name_cn)
            row = session.scalar(select(EditorTag).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorTag(
                    id=tag_id,
                    code=provided_code or _build_code("TAG", name_cn, max_length=50),
                    name=name_cn,
                    tag_type="1",
                    description=_ensure_text(payload.get("description"), ""),
                    color=payload.get("color"),
                    icon=payload.get("icon"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name = name_cn
                row.description = _ensure_text(payload.get("description"), row.description)
                row.color = payload.get("color")
                row.icon = payload.get("icon")
                row.delete_flag = "N"
            session.commit()
            session.refresh(row)
            return row

    def deactivate_business_tag(self, tag_id: str) -> bool:
        with self._sf() as session:
            row = session.get(EditorTag, tag_id)
            if row is None:
                return False
            row.delete_flag = "Y"
            session.commit()
            return True

    def list_relation_categories(self) -> list[EditorRelationCategory]:
        with self._sf() as session:
            stmt = (
                select(EditorRelationCategory)
                .where(
                    EditorRelationCategory.delete_flag == "N",
                    EditorRelationCategory.enabled_flag == "Y",
                )
                .order_by(EditorRelationCategory.sort_order, EditorRelationCategory.creation_date)
            )
            return list(session.scalars(stmt))

    def list_relation_types(self) -> list[EditorRelationType]:
        with self._sf() as session:
            stmt = (
                select(EditorRelationType)
                .where(
                    EditorRelationType.delete_flag == "N",
                    EditorRelationType.enabled_flag == "Y",
                )
                .order_by(EditorRelationType.rel_cat_code, EditorRelationType.creation_date, EditorRelationType.name_cn)
            )
            return list(session.scalars(stmt))

    def upsert_relation_category(self, payload: dict[str, Any]) -> EditorRelationCategory:
        category_id = str(payload.get("id") or _new_id())
        name_cn = _ensure_text(payload.get("name_cn"), "未命名关系分类")
        provided_code = _ensure_text(payload.get("code"))
        with self._sf() as session:
            lookup_conditions = [EditorRelationCategory.id == category_id]
            if provided_code:
                lookup_conditions.append(EditorRelationCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorRelationCategory.name_cn == name_cn)
            row = session.scalar(select(EditorRelationCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorRelationCategory(
                    id=category_id,
                    code=provided_code or _build_code("REL_CAT", name_cn),
                    name_cn=name_cn,
                    name_en=payload.get("name_en"),
                    description=_ensure_text(payload.get("description"), f"{name_cn}关系分类"),
                    sort_order=int(payload.get("sort_order") or 0),
                    enabled_flag=_bool_to_flag(payload.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn
                row.name_en = payload.get("name_en")
                row.description = _ensure_text(payload.get("description"), row.description)
                row.sort_order = int(payload.get("sort_order") or 0)
                row.enabled_flag = _bool_to_flag(payload.get("is_active"), row.enabled_flag)
                row.delete_flag = "N"
            session.commit()
            session.refresh(row)
            return row

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def list_entity_templates(self, skip: int = 0, limit: int = 100) -> list[EditorEntity]:
        with self._sf() as session:
            stmt = (
                select(EditorEntity)
                .where(
                    EditorEntity.delete_flag == "N",
                    EditorEntity.enabled_flag == "Y",
                )
                .order_by(EditorEntity.creation_date)
                .offset(skip)
                .limit(limit)
            )
            return list(session.scalars(stmt))

    def upsert_entity_template(self, payload: dict[str, Any]) -> EditorEntity:
        entity_id = str(payload.get("id") or _new_id())
        name_cn = _ensure_text(payload.get("name_cn"), "未命名实体")
        metadata = payload.get("metadata_json") or {}
        provided_code = _ensure_text(payload.get("code"))
        with self._sf() as session:
            category = self._resolve_entity_category(session, str(payload.get("category_id") or "concept"))
            lookup_conditions = [EditorEntity.id == entity_id]
            if provided_code:
                lookup_conditions.append(EditorEntity.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorEntity.name_cn == name_cn)
            row = session.scalar(select(EditorEntity).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorEntity(
                    id=entity_id,
                    dom_code=_ensure_text(metadata.get("domain_code"), DEFAULT_DOMAIN_CODE),
                    ent_cat_code=category.code,
                    code=provided_code or _build_scoped_code(
                        "ENT",
                        name_cn,
                        entity_id,
                        fallback=entity_id[:8].upper(),
                    ),
                    name_cn=name_cn,
                    name_en=metadata.get("name_en"),
                    description=_ensure_text(payload.get("description"), f"{name_cn}实体"),
                    source_metadata_table_name=_ensure_text(
                        metadata.get("sourceMetadataTableName"),
                        "",
                    ),
                    enabled_flag="Y",
                )
                session.add(row)
            else:
                row.dom_code = _ensure_text(metadata.get("domain_code"), row.dom_code or DEFAULT_DOMAIN_CODE)
                row.ent_cat_code = category.code
                row.code = provided_code or row.code
                row.name_cn = name_cn
                row.name_en = metadata.get("name_en")
                row.description = _ensure_text(payload.get("description"), row.description)
                row.source_metadata_table_name = _ensure_text(
                    metadata.get("sourceMetadataTableName"), row.source_metadata_table_name
                )
                row.enabled_flag = "Y"
                row.delete_flag = "N"
            session.commit()
            session.refresh(row)
            return row

    def deactivate_entity_template(self, template_id: str) -> bool:
        with self._sf() as session:
            row = session.get(EditorEntity, template_id)
            if row is None:
                return False
            row.delete_flag = "Y"
            session.execute(
                update(EditorProperty)
                .where(EditorProperty.entity_code == row.code)
                .values(delete_flag="Y")
            )
            session.commit()
            return True

    # ------------------------------------------------------------------
    # Versioned model snapshots
    # ------------------------------------------------------------------

    def list_models(self, skip: int = 0, limit: int = 10) -> list[EditorVersion]:
        with self._sf() as session:
            stmt = (
                select(EditorVersion)
                .where(EditorVersion.delete_flag == "N")
                .order_by(EditorVersion.creation_date.desc(), EditorVersion.version_no.desc())
                .offset(skip)
                .limit(limit)
            )
            return list(session.scalars(stmt))

    def get_model_detail(self, model_id: str) -> tuple[EditorVersion | None, list[dict[str, Any]], list[dict[str, Any]]]:
        with self._sf() as session:
            version = session.get(EditorVersion, model_id)
            if version is None or version.delete_flag == "Y":
                return None, [], []
            snapshot = version.snapshot_json or {}
            return version, list(snapshot.get("nodes") or []), list(snapshot.get("edges") or [])

    def create_model_snapshot(self, payload: dict[str, Any]) -> EditorVersion:
        with self._sf() as session:
            self._ensure_defaults(session)
            workspace = self._get_default_workspace(session)
            snapshot = self._build_editor_snapshot(payload)
            self._persist_draft(session, workspace, snapshot, source="MANUAL")
            version = self._create_version(session, workspace, snapshot, save_type="MANUAL")
            self._sync_snapshot_to_template_layer(session, snapshot)
            session.commit()
            session.refresh(version)
            return version

    def create_imported_model(self, payload: dict[str, Any]) -> EditorVersion:
        with self._sf() as session:
            self._ensure_defaults(session)
            self._sync_import_metadata(session, payload.get("metadata"))
            workspace = self._get_default_workspace(session)
            snapshot = self._build_import_snapshot(session, payload)
            self._persist_draft(session, workspace, snapshot, source="IMPORT")
            version = self._create_version(session, workspace, snapshot, save_type="IMPORT")
            self._sync_snapshot_to_template_layer(session, snapshot)
            session.commit()
            session.refresh(version)
            return version

    def publish_current_snapshot(self, payload: dict[str, Any]) -> tuple[EditorVersion, str, str]:
        with self._sf() as session:
            self._ensure_defaults(session)
            workspace = self._get_default_workspace(session)
            snapshot = self._build_editor_snapshot(payload)
            self._persist_draft(session, workspace, snapshot, source="PUBLISH")
            version = self._create_version(session, workspace, snapshot, save_type="PUBLISH", published_flag="Y")
            version.status = "PUBLISHED"
            self._sync_snapshot_to_template_layer(session, snapshot)
            cypher = self._build_neo4j_cypher(version, snapshot, session=session)
            filename = f"{version.code or version.id}.cypher"
            self._create_publish_record(
                session,
                workspace_id=workspace.id,
                version_id=version.id,
                snapshot=snapshot,
                publish_status="SUCCESS",
                artifact_type="text/plain",
                artifact_name=filename,
                artifact_content=cypher,
                error_message=None,
            )
            session.commit()
            session.refresh(version)
            return version, filename, cypher

    def publish_saved_model(self, model_id: str) -> tuple[EditorVersion | None, str, str]:
        with self._sf() as session:
            version = session.get(EditorVersion, model_id)
            if version is None or version.delete_flag == "Y":
                return None, "", ""
            snapshot = version.snapshot_json or {}
            workspace = self._get_default_workspace(session)
            cypher = self._build_neo4j_cypher(version, snapshot, session=session)
            filename = f"{version.code or version.id}.cypher"
            version.published_flag = "Y"
            version.status = "PUBLISHED"
            self._create_publish_record(
                session,
                workspace_id=workspace.id,
                version_id=version.id,
                snapshot=snapshot,
                publish_status="SUCCESS",
                artifact_type="text/plain",
                artifact_name=filename,
                artifact_content=cypher,
                error_message=None,
            )
            session.commit()
            session.refresh(version)
            return version, filename, cypher

    def export_bundle(self, model_id: str) -> tuple[EditorVersion, str]:
        with self._sf() as session:
            version = session.get(EditorVersion, model_id)
            if version is None or version.delete_flag == "Y":
                raise ValueError("MODEL_NOT_FOUND")
            return version, self._build_bundle_json(session, version)

    # ------------------------------------------------------------------
    # Snapshot helpers
    # ------------------------------------------------------------------

    def _build_editor_snapshot(self, payload: dict[str, Any]) -> dict[str, Any]:
        normalized_nodes = [self._normalize_editor_node(item) for item in payload.get("nodes", [])]
        normalized_edges = [self._normalize_editor_edge(item) for item in payload.get("edges", [])]
        return {
            "format": "editor_snapshot",
            "code": _ensure_text(payload.get("code"), f"model-{uuid.uuid4().hex[:8]}"),
            "name": _ensure_text(payload.get("name"), "未命名本体模型"),
            "status": _ensure_text(payload.get("status"), "DRAFT"),
            "description": payload.get("description"),
            "metadata_json": payload.get("metadata_json") or {},
            "nodes": normalized_nodes,
            "edges": normalized_edges,
        }

    def _build_import_snapshot(self, session: Session, payload: dict[str, Any]) -> dict[str, Any]:
        entity_category_refs = self._entity_category_ref_map(session)
        property_category_refs = self._property_category_ref_map(session)
        relation_category_refs = self._relation_category_ref_map(session)
        tag_refs = self._tag_ref_map(session)
        nodes = []
        for index, node_payload in enumerate(payload.get("nodes", [])):
            node_id = _ensure_text(node_payload.get("id"), f"import-node-{index}")
            properties = self._normalize_properties(
                node_payload.get("properties") or [],
                property_category_refs=property_category_refs,
                tag_refs=tag_refs,
            )
            raw_entity_category = _ensure_text(
                node_payload.get("type") or node_payload.get("entity_category"),
                "concept",
            )
            nodes.append(
                {
                    "id": node_id,
                    "entity_template_id": None,
                    "node_name": _ensure_text(node_payload.get("label"), node_id),
                    "display_name": _ensure_text(node_payload.get("label"), node_id),
                    "style_config": {
                        key: node_payload[key]
                        for key in ("x", "y")
                        if node_payload.get(key) is not None
                    },
                    "metadata_json": {
                        "type": entity_category_refs.get(raw_entity_category, raw_entity_category),
                        "description": _ensure_text(node_payload.get("description"), ""),
                        "properties": properties,
                        "domainCode": _ensure_text(node_payload.get("domainCode"), DEFAULT_DOMAIN_CODE),
                        "sourceMetadataTableName": _ensure_text(
                            node_payload.get("sourceMetadataTableName"), ""
                        ),
                    },
                }
            )

        edges = []
        for index, edge_payload in enumerate(payload.get("edges", [])):
            source_id = _ensure_text(edge_payload.get("from_id"))
            target_id = _ensure_text(edge_payload.get("to_id"))
            if not source_id or not target_id:
                continue
            relation_tags = (
                edge_payload.get("relation_tag_ids")
                or edge_payload.get("relationTagIds")
                or edge_payload.get("relation_tags")
                or []
            )
            relation_category_ref = _ensure_text(
                edge_payload.get("relationCategoryId")
                or edge_payload.get("relation_category_id")
                or edge_payload.get("relation_category")
            )
            edges.append(
                {
                    "id": _ensure_text(edge_payload.get("id"), f"import-edge-{index}"),
                    "source_node_config_id": source_id,
                    "target_node_config_id": target_id,
                    "edge_name": _ensure_text(edge_payload.get("label"), "关联"),
                    "style_config": {
                        "arrows": _ensure_text(edge_payload.get("arrows"), "to"),
                        "dashes": bool(edge_payload.get("dashes")),
                    },
                    "property_values": {},
                    "metadata_json": {
                        "relationCategoryId": relation_category_refs.get(
                            relation_category_ref,
                            relation_category_ref,
                        ),
                        "relationTagIds": [
                            tag_refs.get(str(item).strip(), str(item).strip())
                            for item in relation_tags
                            if str(item).strip()
                        ],
                        "relationTypeCode": _ensure_text(edge_payload.get("relationTypeCode"), ""),
                        "sourcePropCode": edge_payload.get("sourcePropCode"),
                        "targetPropCode": edge_payload.get("targetPropCode"),
                        "description": _ensure_text(edge_payload.get("description"), ""),
                        "cardinality": _ensure_text(edge_payload.get("cardinality"), "N:N"),
                        "isTransitive": bool(edge_payload.get("isTransitive")),
                        "isSymmetric": bool(edge_payload.get("isSymmetric")),
                        "sourceFilterContent": edge_payload.get("sourceFilterContent"),
                        "targetFilterContent": edge_payload.get("targetFilterContent"),
                        "joinConditionContent": edge_payload.get("joinConditionContent"),
                        "relationAttributes": edge_payload.get("relationAttributes"),
                    },
                }
            )

        return {
            "format": "editor_snapshot",
            "code": _ensure_text(payload.get("code"), f"import-{uuid.uuid4().hex[:8]}"),
            "name": _ensure_text(payload.get("name"), f"导入模型-{uuid.uuid4().hex[:6]}"),
            "status": _ensure_text(payload.get("status"), "DRAFT"),
            "description": None,
            "metadata_json": {},
            "nodes": nodes,
            "edges": edges,
        }

    def _normalize_editor_node(self, payload: dict[str, Any]) -> dict[str, Any]:
        metadata = dict(payload.get("metadata_json") or {})
        return {
            "id": _ensure_text(payload.get("id"), _new_id()),
            "entity_template_id": payload.get("entity_template_id"),
            "node_name": _ensure_text(payload.get("node_name"), _ensure_text(payload.get("display_name"), "未命名实体")),
            "display_name": _ensure_text(
                payload.get("display_name"),
                _ensure_text(payload.get("node_name"), "未命名实体"),
            ),
            "style_config": dict(payload.get("style_config") or {}),
            "metadata_json": {
                "type": _ensure_text(metadata.get("type"), "concept"),
                "description": _ensure_text(metadata.get("description"), ""),
                "properties": self._normalize_properties(metadata.get("properties") or []),
                "sourceMetadataTableName": _ensure_text(metadata.get("sourceMetadataTableName"), ""),
                "domainCode": _ensure_text(metadata.get("domainCode"), DEFAULT_DOMAIN_CODE),
            },
        }

    def _normalize_editor_edge(self, payload: dict[str, Any]) -> dict[str, Any]:
        metadata = dict(payload.get("metadata_json") or {})
        edge_name = _ensure_text(payload.get("edge_name"), "关联")
        return {
            "id": _ensure_text(payload.get("id"), _new_id()),
            "source_node_config_id": _ensure_text(payload.get("source_node_config_id")),
            "target_node_config_id": _ensure_text(payload.get("target_node_config_id")),
            "edge_name": edge_name,
            "style_config": {
                "arrows": _ensure_text((payload.get("style_config") or {}).get("arrows"), "to"),
                "dashes": bool((payload.get("style_config") or {}).get("dashes")),
            },
            "property_values": dict(payload.get("property_values") or {}),
            "metadata_json": {
                "relationCategoryId": metadata.get("relationCategoryId"),
                "relationTypeCode": _ensure_text(metadata.get("relationTypeCode"), ""),
                "relationTagIds": [
                    str(item).strip()
                    for item in (metadata.get("relationTagIds") or [])
                    if str(item).strip()
                ],
                "sourcePropCode": metadata.get("sourcePropCode"),
                "targetPropCode": metadata.get("targetPropCode"),
                "description": _ensure_text(metadata.get("description"), ""),
                "cardinality": _ensure_text(metadata.get("cardinality"), "N:N"),
                "isTransitive": bool(metadata.get("isTransitive")),
                "isSymmetric": bool(metadata.get("isSymmetric")),
                "sourceFilterContent": metadata.get("sourceFilterContent"),
                "targetFilterContent": metadata.get("targetFilterContent"),
                "joinConditionContent": metadata.get("joinConditionContent"),
                "relationAttributes": metadata.get("relationAttributes"),
            },
        }

    def _normalize_properties(
        self,
        raw_properties: list[Any],
        *,
        property_category_refs: dict[str, str] | None = None,
        tag_refs: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        property_category_refs = property_category_refs or {}
        tag_refs = tag_refs or {}
        normalized: list[dict[str, Any]] = []
        for index, item in enumerate(raw_properties):
            if not isinstance(item, dict):
                continue
            prop_id = _ensure_text(item.get("id"), f"prop-{index}")
            raw_category_ref = _ensure_text(item.get("categoryId") or item.get("category"))
            raw_tag_values = item.get("tagIds") or item.get("tags") or []
            normalized.append(
                {
                    "id": prop_id,
                    "name": _ensure_text(item.get("name"), prop_id),
                    "type": _ensure_text(item.get("type") or item.get("data_type"), "string"),
                    "categoryId": property_category_refs.get(raw_category_ref, raw_category_ref) or None,
                    "tagIds": [
                        tag_refs.get(str(tag_id).strip(), str(tag_id).strip())
                        for tag_id in raw_tag_values
                        if str(tag_id).strip()
                    ],
                    "description": _ensure_text(item.get("description"), ""),
                    "propTypeCode": _ensure_text(item.get("propTypeCode"), ""),
                    "sourceMetadataColumnName": _ensure_text(item.get("sourceMetadataColumnName"), ""),
                    "constraints": item.get("constraints"),
                }
            )
        return normalized

    def _persist_draft(
        self,
        session: Session,
        workspace: EditorWorkspace,
        snapshot: dict[str, Any],
        *,
        source: str,
    ) -> None:
        draft = session.scalar(
            select(EditorDraft).where(EditorDraft.workspace_id == workspace.id)
        )
        checksum = _checksum(snapshot)
        if draft is None:
            draft = EditorDraft(
                id=_new_id(),
                workspace_id=workspace.id,
                draft_json=snapshot,
                draft_checksum=checksum,
                last_saved_from=source,
            )
            session.add(draft)
            return

        draft.draft_json = snapshot
        draft.draft_checksum = checksum
        draft.last_saved_from = source
        draft.delete_flag = "N"

    def _create_version(
        self,
        session: Session,
        workspace: EditorWorkspace,
        snapshot: dict[str, Any],
        *,
        save_type: str,
        published_flag: str = "N",
    ) -> EditorVersion:
        version_no = int(workspace.latest_version_no or 0) + 1
        version = EditorVersion(
            id=_new_id(),
            workspace_id=workspace.id,
            code=_ensure_text(snapshot.get("code"), f"model-{uuid.uuid4().hex[:8]}"),
            name=_ensure_text(snapshot.get("name"), "未命名本体模型"),
            status=_ensure_text(snapshot.get("status"), "DRAFT"),
            version_no=version_no,
            snapshot_json=snapshot,
            snapshot_checksum=_checksum(snapshot),
            save_type=save_type,
            published_flag=published_flag,
        )
        session.add(version)
        session.flush()
        workspace.latest_version_id = version.id
        workspace.latest_version_no = version_no
        return version

    # ------------------------------------------------------------------
    # Template sync
    # ------------------------------------------------------------------

    def _sync_snapshot_to_template_layer(self, session: Session, snapshot: dict[str, Any]) -> None:
        entity_categories = self._entity_category_maps(session)
        property_categories = self._property_category_maps(session)
        relation_categories = self._relation_category_maps(session)
        node_mappings: dict[str, dict[str, Any]] = {}

        for node in snapshot.get("nodes", []):
            if not isinstance(node, dict):
                continue
            metadata = node.get("metadata_json") or {}
            entity_ref_id = _ensure_text(node.get("entity_template_id") or node.get("id"), _new_id())
            category_ref = _ensure_text(metadata.get("type"), "concept")
            category_code = entity_categories.get(category_ref, entity_categories.get("concept", "ETN_CAT_CONCEPT"))
            display_name = _ensure_text(node.get("display_name") or node.get("node_name"), "未命名实体")
            entity_code = _build_scoped_code(
                "ENT",
                display_name,
                entity_ref_id,
                fallback=entity_ref_id[:8].upper(),
            )

            row = session.get(EditorEntity, entity_ref_id)
            if row is None:
                row = EditorEntity(
                    id=entity_ref_id,
                    dom_code=_ensure_text(metadata.get("domainCode"), DEFAULT_DOMAIN_CODE),
                    ent_cat_code=category_code,
                    code=entity_code,
                    name_cn=display_name,
                    name_en=None,
                    description=_ensure_text(metadata.get("description"), f"{display_name}实体"),
                    source_metadata_table_name=_ensure_text(metadata.get("sourceMetadataTableName"), ""),
                    enabled_flag="Y",
                )
                session.add(row)
            else:
                row.dom_code = _ensure_text(metadata.get("domainCode"), row.dom_code or DEFAULT_DOMAIN_CODE)
                row.ent_cat_code = category_code
                row.code = entity_code
                row.name_cn = display_name
                row.description = _ensure_text(metadata.get("description"), row.description)
                row.source_metadata_table_name = _ensure_text(
                    metadata.get("sourceMetadataTableName"), row.source_metadata_table_name
                )
                row.enabled_flag = "Y"
                row.delete_flag = "N"

            property_code_by_prop_id: dict[str, str] = {}
            default_property_code: str | None = None
            active_property_ids: set[str] = set()
            for prop in metadata.get("properties") or []:
                prop_ref_id = _ensure_text(prop.get("id"), _new_id())
                prop_name = _ensure_text(prop.get("name"), "字段")
                prop_code = _build_property_code(
                    entity_ref_id,
                    prop_name,
                    _lower_camel(prop_ref_id, "prop"),
                )
                property_code_by_prop_id[prop_ref_id] = prop_code
                if default_property_code is None:
                    default_property_code = prop_code
                if prop_name.lower() == "id":
                    default_property_code = prop_code

                prop_cat_ref = _ensure_text(prop.get("categoryId"), "prop_data")
                prop_cat_code = property_categories.get(prop_cat_ref, property_categories.get("prop_data", "PROP_CAT_DATA"))
                prop_type_code = self._ensure_property_type(
                    session,
                    code=_ensure_text(prop.get("propTypeCode"))
                    or _build_code("PROP_TYPE", prop.get("type") or prop_name),
                    prop_cat_code=prop_cat_code,
                    display_name=_ensure_text(prop.get("type"), prop_name),
                )
                property_row_id = f"{entity_ref_id}::{prop_ref_id}"
                active_property_ids.add(property_row_id)
                property_row = session.get(EditorProperty, property_row_id)
                if property_row is None:
                    property_row = EditorProperty(
                        id=property_row_id,
                        entity_code=entity_code,
                        code=prop_code,
                        name_en=_lower_camel(prop_name, "property"),
                        name_cn=prop_name,
                        description=_ensure_text(prop.get("description"), f"{prop_name}字段"),
                        source_metadata_column_name=_ensure_text(prop.get("sourceMetadataColumnName"), ""),
                        prop_type_code=prop_type_code,
                        data_type=_ensure_text(prop.get("type"), "string"),
                        constraints=prop.get("constraints"),
                    )
                    session.add(property_row)
                else:
                    property_row.entity_code = entity_code
                    property_row.code = prop_code
                    property_row.name_en = _lower_camel(prop_name, "property")
                    property_row.name_cn = prop_name
                    property_row.description = _ensure_text(prop.get("description"), f"{prop_name}字段")
                    property_row.source_metadata_column_name = _ensure_text(
                        prop.get("sourceMetadataColumnName"), ""
                    )
                    property_row.prop_type_code = prop_type_code
                    property_row.data_type = _ensure_text(prop.get("type"), "string")
                    property_row.constraints = prop.get("constraints")
                    property_row.delete_flag = "N"
                self._replace_target_tags(
                    session,
                    target_type="PROPERTY",
                    target_id=property_row_id,
                    raw_tags=prop.get("tagIds") or [],
                )
            self._soft_delete_stale_entity_properties(session, entity_ref_id, active_property_ids)

            node_mappings[str(node["id"])] = {
                "entity_id": entity_ref_id,
                "entity_code": entity_code,
                "display_name": display_name,
                "default_property_code": default_property_code,
                "property_code_by_prop_id": property_code_by_prop_id,
            }

        active_relation_ids: set[str] = set()
        for edge in snapshot.get("edges", []):
            if not isinstance(edge, dict):
                continue
            if bool((edge.get("style_config") or {}).get("dashes")):
                continue
            source = node_mappings.get(str(edge.get("source_node_config_id")))
            target = node_mappings.get(str(edge.get("target_node_config_id")))
            if source is None or target is None:
                continue

            metadata = edge.get("metadata_json") or {}
            relation_category_ref = _ensure_text(metadata.get("relationCategoryId"), "rel_mapping")
            relation_category_code = relation_categories.get(
                relation_category_ref,
                relation_categories.get("rel_mapping", "REL_CAT_MAPPING"),
            )
            relation_label = _ensure_text(edge.get("edge_name"), "关联")
            relation_type_code = self._ensure_relation_type(
                session,
                code=_ensure_text(metadata.get("relationTypeCode"))
                or _build_code("REL_TYPE", relation_label),
                relation_category_code=relation_category_code,
                display_name=relation_label,
                cardinality=_ensure_text(metadata.get("cardinality"), "N:N"),
                is_transitive=_bool_to_flag(metadata.get("isTransitive"), "N"),
                is_symmetric=_bool_to_flag(metadata.get("isSymmetric"), "N"),
            )
            source_prop_code = self._resolve_relation_property_code(
                source,
                metadata.get("sourcePropCode"),
            )
            target_prop_code = self._resolve_relation_property_code(
                target,
                metadata.get("targetPropCode"),
            )
            relation_id = _ensure_text(edge.get("id"), _new_id())
            active_relation_ids.add(relation_id)
            relation_row = session.get(EditorRelation, relation_id)
            relation_code = _build_relation_code(
                source["display_name"],
                relation_type_code,
                target["display_name"],
                relation_id,
            )
            if relation_row is None:
                relation_row = EditorRelation(
                    id=relation_id,
                    code=relation_code,
                    name_en=relation_label,
                    name_cn=relation_label,
                    description=_ensure_text(metadata.get("description"), f"{relation_label}关系"),
                    rel_type_code=relation_type_code,
                    source_entity_code=source["entity_code"],
                    source_prop_code=source_prop_code,
                    source_filter_content=metadata.get("sourceFilterContent"),
                    target_entity_code=target["entity_code"],
                    target_prop_code=target_prop_code,
                    target_filter_content=metadata.get("targetFilterContent"),
                    join_condition_content=metadata.get("joinConditionContent"),
                    is_transitive=_bool_to_flag(metadata.get("isTransitive"), "N"),
                    is_symmetric=_bool_to_flag(metadata.get("isSymmetric"), "N"),
                    cardinality=_ensure_text(metadata.get("cardinality"), "N:N"),
                    relation_attributes=metadata.get("relationAttributes"),
                )
                session.add(relation_row)
            else:
                relation_row.code = relation_code
                relation_row.name_en = relation_label
                relation_row.name_cn = relation_label
                relation_row.description = _ensure_text(metadata.get("description"), f"{relation_label}关系")
                relation_row.rel_type_code = relation_type_code
                relation_row.source_entity_code = source["entity_code"]
                relation_row.source_prop_code = source_prop_code
                relation_row.source_filter_content = metadata.get("sourceFilterContent")
                relation_row.target_entity_code = target["entity_code"]
                relation_row.target_prop_code = target_prop_code
                relation_row.target_filter_content = metadata.get("targetFilterContent")
                relation_row.join_condition_content = metadata.get("joinConditionContent")
                relation_row.is_transitive = _bool_to_flag(metadata.get("isTransitive"), "N")
                relation_row.is_symmetric = _bool_to_flag(metadata.get("isSymmetric"), "N")
                relation_row.cardinality = _ensure_text(metadata.get("cardinality"), "N:N")
                relation_row.relation_attributes = metadata.get("relationAttributes")
                relation_row.delete_flag = "N"
            self._replace_target_tags(
                session,
                target_type="RELATION",
                target_id=relation_row.id,
                raw_tags=metadata.get("relationTagIds") or [relation_label],
            )
        self._soft_delete_stale_relations(session, active_relation_ids)

    def _soft_delete_stale_entity_properties(
        self,
        session: Session,
        entity_ref_id: str,
        active_property_ids: set[str],
    ) -> None:
        property_id_prefix = f"{entity_ref_id}::"
        property_ids = list(
            session.scalars(
                select(EditorProperty.id).where(
                    EditorProperty.id.startswith(property_id_prefix),
                    EditorProperty.delete_flag == "N",
                )
            )
        )
        stale_property_ids = [property_id for property_id in property_ids if property_id not in active_property_ids]
        if not stale_property_ids:
            return
        session.execute(
            update(EditorTagRelation)
            .where(
                EditorTagRelation.target_type == "PROPERTY",
                EditorTagRelation.target_id.in_(stale_property_ids),
                EditorTagRelation.delete_flag == "N",
            )
            .values(delete_flag="Y")
        )
        session.execute(
            update(EditorProperty)
            .where(
                EditorProperty.id.in_(stale_property_ids),
                EditorProperty.delete_flag == "N",
            )
            .values(delete_flag="Y")
        )

    def _soft_delete_stale_relations(self, session: Session, active_relation_ids: set[str]) -> None:
        relation_ids = list(
            session.scalars(
                select(EditorRelation.id).where(EditorRelation.delete_flag == "N")
            )
        )
        stale_relation_ids = [relation_id for relation_id in relation_ids if relation_id not in active_relation_ids]
        if not stale_relation_ids:
            return
        session.execute(
            update(EditorTagRelation)
            .where(
                EditorTagRelation.target_type == "RELATION",
                EditorTagRelation.target_id.in_(stale_relation_ids),
                EditorTagRelation.delete_flag == "N",
            )
            .values(delete_flag="Y")
        )
        session.execute(
            update(EditorRelation)
            .where(
                EditorRelation.id.in_(stale_relation_ids),
                EditorRelation.delete_flag == "N",
            )
            .values(delete_flag="Y")
        )

    def _replace_target_tags(
        self,
        session: Session,
        *,
        target_type: str,
        target_id: str,
        raw_tags: list[Any],
    ) -> None:
        session.execute(
            update(EditorTagRelation)
            .where(
                EditorTagRelation.target_type == target_type,
                EditorTagRelation.target_id == target_id,
                EditorTagRelation.delete_flag == "N",
            )
            .values(delete_flag="Y")
        )
        for raw_tag in raw_tags:
            tag = self._ensure_tag(session, raw_tag)
            if tag is None:
                continue
            session.add(
                EditorTagRelation(
                    id=_new_id(),
                    tag_id=tag.id,
                    target_type=target_type,
                    target_id=target_id,
                )
            )

    def _ensure_tag(self, session: Session, raw_tag: Any) -> EditorTag | None:
        tag_value = _ensure_text(raw_tag)
        if not tag_value:
            return None

        existing = session.scalar(
            select(EditorTag).where(
                or_(EditorTag.id == tag_value, EditorTag.name == tag_value, EditorTag.code == tag_value),
            )
        )
        if existing is not None:
            existing.delete_flag = "N"
            return existing

        tag = EditorTag(
            id=_build_code("tag", tag_value, max_length=64).lower(),
            code=_build_code("TAG", tag_value, max_length=50),
            name=tag_value,
            tag_type="1",
            description="",
        )
        session.add(tag)
        session.flush()
        return tag

    def _ensure_property_type(
        self,
        session: Session,
        *,
        code: str,
        prop_cat_code: str,
        display_name: str,
    ) -> str:
        normalized_code = _ensure_text(code) or "PROP_TYPE_GENERIC"
        row = session.scalar(
            select(EditorPropertyType).where(EditorPropertyType.code == normalized_code)
        )
        if row is None:
            row = EditorPropertyType(
                id=_new_id(),
                prop_cat_code=prop_cat_code,
                code=normalized_code,
                name_cn=display_name,
                name_en=_lower_camel(display_name, "propertyType"),
                description=f"{display_name}属性类型",
                enabled_flag="Y",
            )
            session.add(row)
        else:
            row.enabled_flag = "Y"
            row.delete_flag = "N"
        return normalized_code

    def _ensure_relation_type(
        self,
        session: Session,
        *,
        code: str,
        relation_category_code: str,
        display_name: str,
        cardinality: str,
        is_transitive: str,
        is_symmetric: str,
    ) -> str:
        normalized_code = _ensure_text(code) or "REL_TYPE_RELATED_TO"
        row = session.scalar(
            select(EditorRelationType).where(EditorRelationType.code == normalized_code)
        )
        if row is None:
            row = EditorRelationType(
                id=_new_id(),
                rel_cat_code=relation_category_code,
                code=normalized_code,
                name_cn=display_name,
                name_en=_lower_camel(display_name, "relationType"),
                description=f"{display_name}关系类型",
                cardinality=cardinality,
                is_transitive=is_transitive,
                is_symmetric=is_symmetric,
                enabled_flag="Y",
            )
            session.add(row)
        else:
            row.enabled_flag = "Y"
            row.delete_flag = "N"
        return normalized_code

    def _resolve_relation_property_code(
        self, node_mapping: dict[str, Any], requested_code: Any
    ) -> str | None:
        requested = _ensure_text(requested_code)
        if requested:
            return node_mapping["property_code_by_prop_id"].get(requested, requested)
        return node_mapping.get("default_property_code")

    # ------------------------------------------------------------------
    # Import/export helpers
    # ------------------------------------------------------------------

    def _sync_import_metadata(self, session: Session, metadata: Any) -> None:
        if not isinstance(metadata, dict):
            return

        for item in list(metadata.get("entity_categories") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名实体分类")
            lookup_conditions = [EditorEntityCategory.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorEntityCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorEntityCategory.name_cn == name_cn)
            row = session.scalar(select(EditorEntityCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorEntityCategory(
                    id=row_id,
                    code=provided_code or _build_code("ETN_CAT", item.get("name_cn") or item.get("id") or "ENTITY"),
                    name_cn=name_cn,
                    description=item.get("description") or "导入实体分类",
                    color=item.get("color"),
                    icon=item.get("icon"),
                    sort_order=int(item.get("sort_order") or 0),
                    enabled_flag=_bool_to_flag(item.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn or row.name_cn
                row.description = item.get("description") or row.description
                row.color = item.get("color")
                row.icon = item.get("icon")
                row.sort_order = int(item.get("sort_order") or 0)
                row.enabled_flag = _bool_to_flag(item.get("is_active"), "Y")
                row.delete_flag = "N"

        for item in list(metadata.get("property_categories") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名属性分类")
            lookup_conditions = [EditorPropertyCategory.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorPropertyCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorPropertyCategory.name_cn == name_cn)
            row = session.scalar(select(EditorPropertyCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorPropertyCategory(
                    id=row_id,
                    code=provided_code or _build_code("PROP_CAT", item.get("name_cn") or item.get("id") or "PROPERTY"),
                    name_cn=name_cn,
                    category_type=item.get("category_type") or "DATA",
                    description=item.get("description") or "导入属性分类",
                    color=item.get("color"),
                    sort_order=int(item.get("sort_order") or 0),
                    enabled_flag=_bool_to_flag(item.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn or row.name_cn
                row.category_type = item.get("category_type") or row.category_type
                row.description = item.get("description") or row.description
                row.color = item.get("color")
                row.sort_order = int(item.get("sort_order") or 0)
                row.enabled_flag = _bool_to_flag(item.get("is_active"), "Y")
                row.delete_flag = "N"

        for item in list(metadata.get("business_tags") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名标签")
            lookup_conditions = [EditorTag.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorTag.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorTag.name == name_cn)
            row = session.scalar(select(EditorTag).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorTag(
                    id=row_id,
                    code=provided_code or _build_code("TAG", item.get("name_cn") or item.get("id") or "TAG", max_length=50),
                    name=name_cn,
                    description=item.get("description") or "",
                    color=item.get("color"),
                    icon=item.get("icon"),
                    tag_type="1",
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name = name_cn or row.name
                row.description = item.get("description") or row.description
                row.color = item.get("color")
                row.icon = item.get("icon")
                row.delete_flag = "N"

        for item in list(metadata.get("relation_categories") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名关系分类")
            lookup_conditions = [EditorRelationCategory.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorRelationCategory.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorRelationCategory.name_cn == name_cn)
            row = session.scalar(select(EditorRelationCategory).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorRelationCategory(
                    id=row_id,
                    code=provided_code or _build_code("REL_CAT", item.get("name_cn") or item.get("id") or "RELATION"),
                    name_cn=name_cn,
                    description=item.get("description") or "导入关系分类",
                    sort_order=int(item.get("sort_order") or 0),
                    enabled_flag="Y",
                )
                session.add(row)
            else:
                row.code = provided_code or row.code
                row.name_cn = name_cn or row.name_cn
                row.description = item.get("description") or row.description
                row.sort_order = int(item.get("sort_order") or 0)
                row.enabled_flag = "Y"
                row.delete_flag = "N"

        for item in list(metadata.get("domains") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名业务域")
            lookup_conditions = [EditorDomain.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorDomain.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorDomain.name_cn == name_cn)
            row = session.scalar(select(EditorDomain).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorDomain(
                    id=row_id,
                    code=provided_code or _build_code("DOM", item.get("name_cn") or item.get("id") or "DOMAIN"),
                    name_cn=name_cn,
                    description=item.get("description") or "导入业务域",
                    enabled_flag=_bool_to_flag(item.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.enabled_flag = _bool_to_flag(item.get("is_active"), row.enabled_flag or "Y")
                row.delete_flag = "N"

        for item in list(metadata.get("property_types") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名属性类型")
            prop_cat_code = _ensure_text(item.get("prop_cat_code"), "PROP_CAT_DATA")
            lookup_conditions = [EditorPropertyType.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorPropertyType.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorPropertyType.name_cn == name_cn)
            row = session.scalar(select(EditorPropertyType).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorPropertyType(
                    id=row_id,
                    prop_cat_code=prop_cat_code,
                    code=provided_code or _build_code("PROP_TYPE", item.get("name_cn") or item.get("id") or "TYPE"),
                    name_cn=name_cn,
                    name_en=_lower_camel(name_cn, "propertyType"),
                    description=item.get("description") or f"{name_cn}属性类型",
                    enabled_flag=_bool_to_flag(item.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.enabled_flag = _bool_to_flag(item.get("is_active"), row.enabled_flag or "Y")
                row.delete_flag = "N"

        for item in list(metadata.get("relation_types") or []):
            if not isinstance(item, dict):
                continue
            row_id = str(item.get("id") or _new_id())
            provided_code = _ensure_text(item.get("code"))
            name_cn = _ensure_text(item.get("name_cn"), "未命名关系类型")
            rel_cat_code = _ensure_text(item.get("rel_cat_code"), "REL_CAT_MAPPING")
            lookup_conditions = [EditorRelationType.id == row_id]
            if provided_code:
                lookup_conditions.append(EditorRelationType.code == provided_code)
            if name_cn:
                lookup_conditions.append(EditorRelationType.name_cn == name_cn)
            row = session.scalar(select(EditorRelationType).where(or_(*lookup_conditions)).limit(1))
            if row is None:
                row = EditorRelationType(
                    id=row_id,
                    rel_cat_code=rel_cat_code,
                    code=provided_code or _build_code("REL_TYPE", item.get("name_cn") or item.get("id") or "RELATED"),
                    name_cn=name_cn,
                    name_en=_lower_camel(name_cn, "relationType"),
                    description=item.get("description") or f"{name_cn}关系类型",
                    cardinality=_ensure_text(item.get("cardinality"), "N:N"),
                    is_transitive=_bool_to_flag(item.get("is_transitive"), "N"),
                    is_symmetric=_bool_to_flag(item.get("is_symmetric"), "N"),
                    enabled_flag=_bool_to_flag(item.get("is_active"), "Y"),
                )
                session.add(row)
            else:
                row.enabled_flag = _bool_to_flag(item.get("is_active"), row.enabled_flag or "Y")
                row.delete_flag = "N"

    def _build_bundle_json(self, session: Session, version: EditorVersion) -> str:
        from core.editor.exporters import build_model_bundle, dumps_bundle
        from types import SimpleNamespace

        snapshot = version.snapshot_json or {}
        entity_category_map = self._entity_category_name_map(session)
        property_category_map = self._property_category_name_map(session)
        business_tag_map = self._business_tag_name_map(session)
        relation_category_map = self._relation_category_name_map(session)

        model = SimpleNamespace(
            id=version.id,
            code=version.code,
            name=version.name,
            status=version.status,
            save_time=version.creation_date,
        )
        nodes = [
            SimpleNamespace(
                id=item["id"],
                display_name=item.get("display_name"),
                node_name=item.get("node_name"),
                style_config=item.get("style_config") or {},
                metadata_col=item.get("metadata_json") or {},
            )
            for item in snapshot.get("nodes") or []
        ]
        edges = [
            SimpleNamespace(
                id=item["id"],
                source_node_config_id=item.get("source_node_config_id"),
                target_node_config_id=item.get("target_node_config_id"),
                edge_name=item.get("edge_name"),
                style_config=item.get("style_config") or {},
                metadata_col=item.get("metadata_json") or {},
            )
            for item in snapshot.get("edges") or []
        ]
        metadata_catalogs = {
            "entity_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "color": item.color,
                    "icon": item.icon,
                    "description": item.description,
                    "sort_order": item.sort_order,
                    "is_active": _as_bool(item.enabled_flag, item.delete_flag),
                }
                for item in self.list_entity_categories()
            ],
            "property_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "color": item.color,
                    "sort_order": item.sort_order,
                    "is_active": _as_bool(item.enabled_flag, item.delete_flag),
                }
                for item in self.list_property_categories()
            ],
            "business_tags": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name,
                    "color": item.color,
                    "icon": item.icon,
                    "description": item.description,
                    "is_active": item.delete_flag != "Y",
                }
                for item in self.list_business_tags()
            ],
            "relation_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "description": item.description,
                    "sort_order": item.sort_order,
                }
                for item in self.list_relation_categories()
            ],
            "domains": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "description": item.description,
                    "is_active": _as_bool(item.enabled_flag, item.delete_flag),
                }
                for item in self.list_domains()
            ],
            "property_types": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "prop_cat_code": item.prop_cat_code,
                    "description": item.description,
                    "is_active": _as_bool(item.enabled_flag, item.delete_flag),
                }
                for item in self.list_property_types()
            ],
            "relation_types": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "rel_cat_code": item.rel_cat_code,
                    "description": item.description,
                    "cardinality": item.cardinality,
                    "is_transitive": item.is_transitive == "Y",
                    "is_symmetric": item.is_symmetric == "Y",
                    "is_active": _as_bool(item.enabled_flag, item.delete_flag),
                }
                for item in self.list_relation_types()
            ],
        }
        bundle = build_model_bundle(
            model,
            nodes,
            edges,
            entity_category_map=entity_category_map,
            property_category_map=property_category_map,
            business_tag_map=business_tag_map,
            relation_category_map=relation_category_map,
            relation_type_map={},
            metadata_catalogs=metadata_catalogs,
        )
        return dumps_bundle(bundle)

    def _build_neo4j_cypher(
        self,
        version: EditorVersion,
        snapshot: dict[str, Any],
        *,
        session: Session | None = None,
    ) -> str:
        from core.editor.exporters import build_neo4j_cypher
        from types import SimpleNamespace

        if session is None:
            with self._sf() as read_session:
                entity_category_map = self._entity_category_name_map(read_session)
                property_category_map = self._property_category_name_map(read_session)
                business_tag_map = self._business_tag_name_map(read_session)
                relation_category_map = self._relation_category_name_map(read_session)
        else:
            entity_category_map = self._entity_category_name_map(session)
            property_category_map = self._property_category_name_map(session)
            business_tag_map = self._business_tag_name_map(session)
            relation_category_map = self._relation_category_name_map(session)

        nodes = [
            SimpleNamespace(
                id=item["id"],
                display_name=item.get("display_name"),
                node_name=item.get("node_name"),
                style_config=item.get("style_config") or {},
                metadata_col=item.get("metadata_json") or {},
            )
            for item in snapshot.get("nodes") or []
        ]
        edges = [
            SimpleNamespace(
                id=item["id"],
                source_node_config_id=item.get("source_node_config_id"),
                target_node_config_id=item.get("target_node_config_id"),
                edge_name=item.get("edge_name"),
                style_config=item.get("style_config") or {},
                metadata_col=item.get("metadata_json") or {},
            )
            for item in snapshot.get("edges") or []
        ]
        return build_neo4j_cypher(
            version.name,
            nodes,
            edges,
            entity_category_map=entity_category_map,
            property_category_map=property_category_map,
            business_tag_map=business_tag_map,
            relation_category_map=relation_category_map,
            relation_type_map={},
        )

    def _create_publish_record(
        self,
        session: Session,
        *,
        workspace_id: str,
        version_id: str | None,
        snapshot: dict[str, Any],
        publish_status: str,
        artifact_type: str,
        artifact_name: str,
        artifact_content: str | None,
        error_message: str | None,
    ) -> None:
        session.add(
            EditorPublishRecord(
                id=_new_id(),
                workspace_id=workspace_id,
                version_id=version_id,
                target="neo4j",
                publish_status=publish_status,
                artifact_type=artifact_type,
                artifact_name=artifact_name,
                artifact_content=artifact_content,
                snapshot_json=snapshot,
                error_message=error_message,
            )
        )

    # ------------------------------------------------------------------
    # Lookup helpers
    # ------------------------------------------------------------------

    def _get_default_workspace(self, session: Session) -> EditorWorkspace:
        workspace = session.get(EditorWorkspace, DEFAULT_WORKSPACE_ID)
        if workspace is None:
            raise RuntimeError("DEFAULT_WORKSPACE_MISSING")
        return workspace

    def _resolve_entity_category(self, session: Session, ref: str) -> EditorEntityCategory:
        row = session.scalar(
            select(EditorEntityCategory).where(
                or_(EditorEntityCategory.id == ref, EditorEntityCategory.code == ref),
                EditorEntityCategory.delete_flag == "N",
            )
        )
        if row is not None:
            return row
        fallback = session.get(EditorEntityCategory, "concept")
        if fallback is not None:
            return fallback
        raise RuntimeError("ENTITY_CATEGORY_NOT_FOUND")

    def _entity_category_maps(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorEntityCategory).where(EditorEntityCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.code for row in rows}
        mapping.update({row.code: row.code for row in rows})
        mapping.update({row.name_cn: row.code for row in rows if row.name_cn})
        return mapping

    def _property_category_maps(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorPropertyCategory).where(EditorPropertyCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.code for row in rows}
        mapping.update({row.code: row.code for row in rows})
        mapping.update({row.name_cn: row.code for row in rows if row.name_cn})
        return mapping

    def _relation_category_maps(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorRelationCategory).where(EditorRelationCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.code for row in rows}
        mapping.update({row.code: row.code for row in rows})
        mapping.update({row.name_cn: row.code for row in rows if row.name_cn})
        return mapping

    def _entity_category_ref_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorEntityCategory).where(EditorEntityCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.id for row in rows}
        mapping.update({row.code: row.id for row in rows})
        mapping.update({row.name_cn: row.id for row in rows if row.name_cn})
        return mapping

    def _property_category_ref_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorPropertyCategory).where(EditorPropertyCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.id for row in rows}
        mapping.update({row.code: row.id for row in rows})
        mapping.update({row.name_cn: row.id for row in rows if row.name_cn})
        return mapping

    def _relation_category_ref_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorRelationCategory).where(EditorRelationCategory.delete_flag == "N")
            )
        )
        mapping = {row.id: row.id for row in rows}
        mapping.update({row.code: row.id for row in rows})
        mapping.update({row.name_cn: row.id for row in rows if row.name_cn})
        return mapping

    def _tag_ref_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorTag).where(EditorTag.delete_flag == "N")
            )
        )
        mapping = {row.id: row.id for row in rows}
        mapping.update({row.code: row.id for row in rows})
        mapping.update({row.name: row.id for row in rows if row.name})
        return mapping

    def _entity_category_name_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorEntityCategory).where(EditorEntityCategory.delete_flag == "N")
            )
        )
        return {row.id: row.name_cn for row in rows}

    def _property_category_name_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorPropertyCategory).where(EditorPropertyCategory.delete_flag == "N")
            )
        )
        return {row.id: row.name_cn for row in rows}

    def _relation_category_name_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorRelationCategory).where(EditorRelationCategory.delete_flag == "N")
            )
        )
        return {row.id: row.name_cn for row in rows}

    def _business_tag_name_map(self, session: Session) -> dict[str, str]:
        rows = list(
            session.scalars(
                select(EditorTag).where(EditorTag.delete_flag == "N")
            )
        )
        mapping = {row.id: row.name for row in rows}
        mapping.update({row.code: row.name for row in rows})
        mapping.update({row.name: row.name for row in rows})
        return mapping
