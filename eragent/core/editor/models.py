"""本体建模编辑器 ORM 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from core.database.models import Base


class EditorAuditMixin:
    """编辑器审计字段。"""

    created_by: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default="0")
    creation_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    last_updated_by: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    last_update_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class EditorSoftDeleteMixin:
    """软删除字段。"""

    delete_flag: Mapped[str] = mapped_column(
        String(1), nullable=False, default="N", server_default="N"
    )


class EditorEnableMixin:
    """启停字段。"""

    enabled_flag: Mapped[str] = mapped_column(
        String(1), nullable=False, default="Y", server_default="Y"
    )


class EditorBusinessProcess(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """业务流程。"""

    __tablename__ = "ontology_business_processes_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    process_owner: Mapped[str | None] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        Index("ix_ontology_business_processes_t_delete_flag", "delete_flag"),
    )


class EditorProcessActivity(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """流程活动。"""

    __tablename__ = "ontology_process_actives_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    process_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    seq: Mapped[str] = mapped_column(String(3), nullable=False)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    responsible_role: Mapped[str | None] = mapped_column(String(500), nullable=True)
    participating_roles: Mapped[str | None] = mapped_column(String(500), nullable=True)
    input_business_item: Mapped[str | None] = mapped_column(String(100), nullable=True)
    output_business_item: Mapped[str | None] = mapped_column(String(100), nullable=True)

    __table_args__ = (
        Index("ix_ontology_process_actives_t_delete_flag", "delete_flag"),
    )


class EditorDomain(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """业务域。"""

    __tablename__ = "ontology_domains_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)

    __table_args__ = (Index("ix_ontology_domains_t_delete_flag", "delete_flag"),)


class EditorEntityCategory(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """实体分类。"""

    __tablename__ = "ontology_entity_categories_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    __table_args__ = (
        Index("ix_ontology_entity_categories_t_delete_sort", "delete_flag", "sort_order"),
    )


class EditorPropertyCategory(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """属性分类。"""

    __tablename__ = "ontology_property_categories_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    category_type: Mapped[str] = mapped_column(String(30), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    __table_args__ = (
        Index("ix_ontology_property_categories_t_delete_sort", "delete_flag", "sort_order"),
    )


class EditorPropertyType(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """属性类型。"""

    __tablename__ = "ontology_property_types_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    prop_cat_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)

    __table_args__ = (
        Index("ix_ontology_property_types_t_delete_flag", "delete_flag"),
    )


class EditorRelationCategory(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """关系分类。"""

    __tablename__ = "ontology_relation_categories_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    sort_order: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )

    __table_args__ = (
        Index("ix_ontology_relation_categories_t_delete_sort", "delete_flag", "sort_order"),
    )


class EditorRelationType(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """关系类型。"""

    __tablename__ = "ontology_relation_types_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    rel_cat_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    inverse_rel_type_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    is_transitive: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")
    is_symmetric: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")
    cardinality: Mapped[str] = mapped_column(String(20), nullable=False, default="N:N", server_default="N:N")

    __table_args__ = (
        Index("ix_ontology_relation_types_t_delete_flag", "delete_flag"),
    )


class EditorRuleCategory(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """规则分类。"""

    __tablename__ = "ontology_rule_categories_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)

    __table_args__ = (Index("ix_ontology_rule_categories_t_delete_flag", "delete_flag"),)


class EditorSourceMetadata(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """数据源元信息。"""

    __tablename__ = "ontology_source_metadata_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_name: Mapped[str] = mapped_column(String(64), nullable=False)
    table_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    column_name: Mapped[str] = mapped_column(String(128), nullable=False)
    data_type: Mapped[str] = mapped_column(String(128), nullable=False)
    is_not_null: Mapped[str | None] = mapped_column(String(1), nullable=True)
    column_default: Mapped[str | None] = mapped_column(Text, nullable=True)
    column_comment: Mapped[str] = mapped_column(Text, nullable=False)
    column_comment_cn: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        Index(
            "ix_ontology_source_metadata_t_lookup",
            "source_type",
            "schema_name",
            "table_name",
            "column_name",
        ),
    )


class EditorEntity(Base, EditorAuditMixin, EditorSoftDeleteMixin, EditorEnableMixin):
    """实体定义。"""

    __tablename__ = "ontology_entities_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    dom_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    ent_cat_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_metadata_table_name: Mapped[str] = mapped_column(String(400), nullable=False, default="", server_default="")

    __table_args__ = (
        Index("ix_ontology_entities_t_delete_flag", "delete_flag"),
        Index("ix_ontology_entities_t_dom_cat", "dom_code", "ent_cat_code"),
    )


class EditorProperty(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """属性定义。"""

    __tablename__ = "ontology_properties_t"

    id: Mapped[str] = mapped_column(String(128), primary_key=True)
    entity_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)
    name_en: Mapped[str | None] = mapped_column(String(100), nullable=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    source_metadata_column_name: Mapped[str] = mapped_column(
        String(128), nullable=False, default="", server_default=""
    )
    prop_type_code: Mapped[str] = mapped_column(String(30), nullable=False)
    data_type: Mapped[str] = mapped_column(String(30), nullable=False)
    constraints: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_ontology_properties_t_delete_flag", "delete_flag"),
    )


class EditorRelation(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """关系定义。"""

    __tablename__ = "ontology_relations_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(400), nullable=False, unique=True)
    name_en: Mapped[str] = mapped_column(String(400), nullable=False)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(1000), nullable=False)
    rel_type_code: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    source_entity_code: Mapped[str] = mapped_column(String(30), nullable=False)
    source_prop_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    source_filter_content: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    target_entity_code: Mapped[str] = mapped_column(String(30), nullable=False)
    target_prop_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    target_filter_content: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    join_condition_content: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_transitive: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")
    is_symmetric: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")
    cardinality: Mapped[str] = mapped_column(String(20), nullable=False, default="N:N", server_default="N:N")
    relation_attributes: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    __table_args__ = (
        Index("ix_ontology_relations_t_delete_flag", "delete_flag"),
    )


class EditorTag(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """标签。"""

    __tablename__ = "ontology_tags_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(1000), nullable=False, unique=True)
    tag_type: Mapped[str] = mapped_column(String(1), nullable=False, default="1", server_default="1")
    description: Mapped[str] = mapped_column(String(1000), nullable=False, default="", server_default="")
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(20), nullable=True)

    __table_args__ = (
        Index("ix_ontology_tags_t_delete_flag", "delete_flag"),
    )


class EditorTagRelation(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """标签关联。"""

    __tablename__ = "ontology_tags_rels_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    tag_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    target_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)

    __table_args__ = (
        Index("ix_ontology_tags_rels_t_target", "target_type", "target_id"),
    )


class EditorWorkspace(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """编辑器工作区。"""

    __tablename__ = "ontology_editor_workspaces_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    domain_code: Mapped[str | None] = mapped_column(String(30), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE", server_default="ACTIVE")
    latest_version_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    latest_version_no: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )


class EditorDraft(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """编辑器草稿。"""

    __tablename__ = "ontology_editor_drafts_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    draft_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    draft_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    last_saved_from: Mapped[str] = mapped_column(String(20), nullable=False, default="MANUAL", server_default="MANUAL")


class EditorVersion(Base, EditorAuditMixin, EditorSoftDeleteMixin):
    """编辑器历史版本。"""

    __tablename__ = "ontology_editor_versions_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT", server_default="DRAFT")
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    snapshot_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    save_type: Mapped[str] = mapped_column(String(20), nullable=False, default="MANUAL", server_default="MANUAL")
    published_flag: Mapped[str] = mapped_column(String(1), nullable=False, default="N", server_default="N")

    __table_args__ = (
        Index("ix_ontology_editor_versions_t_workspace", "workspace_id", "version_no"),
        Index("ix_ontology_editor_versions_t_create_time", "creation_date"),
    )


class EditorPublishRecord(Base, EditorAuditMixin):
    """发布记录。"""

    __tablename__ = "ontology_editor_publish_records_t"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workspace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    target: Mapped[str] = mapped_column(String(20), nullable=False, default="neo4j", server_default="neo4j")
    publish_status: Mapped[str] = mapped_column(String(20), nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(20), nullable=False)
    artifact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    artifact_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    snapshot_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("ix_ontology_editor_publish_records_t_workspace", "workspace_id", "creation_date"),
    )
