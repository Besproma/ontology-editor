"""本体建模编辑器 ORM 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.database.models import Base


class EditorEntityCategory(Base):
    """实体分类。"""

    __tablename__ = "ontology_entity_categories"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    templates: Mapped[list["EditorEntityTemplate"]] = relationship(back_populates="category")

    __table_args__ = (
        Index("ix_ontology_entity_categories_active_sort", "is_active", "sort_order"),
    )


class EditorPropertyCategory(Base):
    """属性分类。"""

    __tablename__ = "ontology_property_categories"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_ontology_property_categories_active_sort", "is_active", "sort_order"),
    )


class EditorBusinessTag(Base):
    """业务标签。"""

    __tablename__ = "ontology_business_tags"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    color: Mapped[str | None] = mapped_column(String(20), nullable=True)
    icon: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_ontology_business_tags_active", "is_active"),)


class EditorRelationCategory(Base):
    """关系分类。"""

    __tablename__ = "ontology_relation_categories"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_ontology_relation_categories_sort", "sort_order"),)


class EditorEntityTemplate(Base):
    """实体模板。"""

    __tablename__ = "ontology_entities_template"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    name_cn: Mapped[str] = mapped_column(String(100), nullable=False)
    category_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("ontology_entity_categories.id"), nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_col: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    category: Mapped[EditorEntityCategory] = relationship(back_populates="templates")

    __table_args__ = (Index("ix_ontology_entities_template_active", "is_active"),)


class EditorModel(Base):
    """模型快照。"""

    __tablename__ = "ontology_models"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    code: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    save_time: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), index=True
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="DRAFT")
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_col: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    nodes: Mapped[list["EditorNodeConfig"]] = relationship(
        back_populates="model",
        cascade="all, delete-orphan",
        order_by="EditorNodeConfig.created_at",
    )
    edges: Mapped[list["EditorEdgeConfig"]] = relationship(
        back_populates="model",
        cascade="all, delete-orphan",
        order_by="EditorEdgeConfig.created_at",
    )


class EditorNodeConfig(Base):
    """模型节点。"""

    __tablename__ = "ontology_nodes_config"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    model_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    entity_template_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    node_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    style_config: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    metadata_col: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    model: Mapped[EditorModel] = relationship(back_populates="nodes")


class EditorEdgeConfig(Base):
    """模型边。"""

    __tablename__ = "ontology_edges_config"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    model_id: Mapped[str] = mapped_column(
        String(50), ForeignKey("ontology_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    relation_template_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_node_config_id: Mapped[str] = mapped_column(String(50), nullable=False)
    target_node_config_id: Mapped[str] = mapped_column(String(50), nullable=False)
    edge_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    style_config: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    property_values: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    metadata_col: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    model: Mapped[EditorModel] = relationship(back_populates="edges")
