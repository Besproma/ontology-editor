"""Editor API 请求/响应模型。"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class EntityCategoryCreate(BaseModel):
    id: str | None = None
    code: str
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    sort_order: int | None = 0
    is_active: bool | None = True


class EntityCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    sort_order: int = 0
    is_active: bool = True


class PropertyCategoryCreate(BaseModel):
    id: str | None = None
    code: str
    name_cn: str
    color: str | None = None
    sort_order: int | None = 0
    is_active: bool | None = True


class PropertyCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name_cn: str
    color: str | None = None
    sort_order: int = 0
    is_active: bool = True


class BusinessTagCreate(BaseModel):
    id: str | None = None
    code: str
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    is_active: bool | None = True


class BusinessTagResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    is_active: bool = True


class RelationCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name_cn: str
    description: str | None = None
    sort_order: int = 0


class EntityTemplateCreate(BaseModel):
    id: str | None = None
    code: str
    name_cn: str
    category_id: str
    description: str | None = None
    metadata_json: dict[str, Any] | None = None


class EntityTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name_cn: str
    category_id: str
    description: str | None = None
    metadata_col: dict[str, Any] | None = None


class NodeConfigCreate(BaseModel):
    id: str | None = None
    entity_template_id: str | None = None
    node_name: str | None = None
    display_name: str | None = None
    style_config: dict[str, Any] | None = None
    metadata_json: dict[str, Any] | None = None


class EdgeConfigCreate(BaseModel):
    id: str | None = None
    relation_template_id: str | None = None
    source_node_config_id: str
    target_node_config_id: str
    edge_name: str | None = None
    style_config: dict[str, Any] | None = None
    property_values: dict[str, Any] | None = None
    metadata_json: dict[str, Any] | None = None


class ModelCreate(BaseModel):
    code: str
    name: str
    status: str = "DRAFT"
    description: str | None = None
    metadata_json: dict[str, Any] | None = None
    nodes: list[NodeConfigCreate] = Field(default_factory=list)
    edges: list[EdgeConfigCreate] = Field(default_factory=list)


class NodeConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    entity_template_id: str | None = None
    node_name: str | None = None
    display_name: str | None = None
    style_config: dict[str, Any] | None = None
    metadata_col: dict[str, Any] | None = None


class EdgeConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    relation_template_id: str | None = None
    source_node_config_id: str
    target_node_config_id: str
    edge_name: str | None = None
    style_config: dict[str, Any] | None = None
    property_values: dict[str, Any] | None = None
    metadata_col: dict[str, Any] | None = None


class ModelResponse(BaseModel):
    id: str
    code: str
    name: str
    save_time: str
    status: str
    description: str | None = None
    metadata_col: dict[str, Any] | None = None


class ModelDetailResponse(ModelResponse):
    nodes: list[NodeConfigResponse] = Field(default_factory=list)
    edges: list[EdgeConfigResponse] = Field(default_factory=list)


class GraphNodePayload(BaseModel):
    id: str
    label: str
    type: str | None = None
    entity_category: str | None = None
    x: float | None = None
    y: float | None = None
    description: str | None = None
    properties: list[Any] = Field(default_factory=list)


class GraphEdgePayload(BaseModel):
    id: str
    from_id: str
    to_id: str
    label: str | None = None
    arrows: str | None = "to"
    dashes: bool | None = False
    relation_tag_ids: list[str] = Field(default_factory=list)
    relation_category_id: str | None = None
    relation_tags: list[str] = Field(default_factory=list)
    relation_category: str | None = None


class EntityCategoryImportPayload(BaseModel):
    id: str | None = None
    code: str | None = None
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    sort_order: int | None = 0
    is_active: bool | None = True


class PropertyCategoryImportPayload(BaseModel):
    id: str | None = None
    code: str | None = None
    name_cn: str
    color: str | None = None
    sort_order: int | None = 0
    is_active: bool | None = True


class BusinessTagImportPayload(BaseModel):
    id: str | None = None
    code: str | None = None
    name_cn: str
    color: str | None = None
    icon: str | None = None
    description: str | None = None
    is_active: bool | None = True


class RelationCategoryImportPayload(BaseModel):
    id: str | None = None
    code: str | None = None
    name_cn: str
    description: str | None = None
    sort_order: int | None = 0


class ModelMetadataImportPayload(BaseModel):
    entity_categories: list[EntityCategoryImportPayload] = Field(default_factory=list)
    property_categories: list[PropertyCategoryImportPayload] = Field(default_factory=list)
    business_tags: list[BusinessTagImportPayload] = Field(default_factory=list)
    relation_categories: list[RelationCategoryImportPayload] = Field(default_factory=list)


class ModelImportPayload(BaseModel):
    name: str | None = None
    code: str | None = None
    status: str | None = "DRAFT"
    metadata: ModelMetadataImportPayload | None = None
    nodes: list[GraphNodePayload] = Field(default_factory=list)
    edges: list[GraphEdgePayload] = Field(default_factory=list)


class ModelExportResponse(BaseModel):
    model_id: str
    target: Literal["neo4j", "bundle"]
    filename: str
    content_type: str
    content: str
