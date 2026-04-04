from typing import List, Optional, Any, Literal
from pydantic import BaseModel

class PropertyCategoryCreate(BaseModel):
    id: Optional[str] = None
    code: str
    name_cn: str
    color: Optional[str] = None
    sort_order: Optional[int] = 0
    is_active: Optional[bool] = True

class PropertyCategoryResponse(BaseModel):
    id: str
    code: str
    name_cn: str
    color: Optional[str] = None
    sort_order: int
    is_active: bool

    class Config:
        from_attributes = True

class BusinessTagCreate(BaseModel):
    id: Optional[str] = None
    code: str
    name_cn: str
    color: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = True

class BusinessTagResponse(BaseModel):
    id: str
    code: str
    name_cn: str
    color: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: bool

    class Config:
        from_attributes = True


class RelationCategoryResponse(BaseModel):
    id: str
    code: str
    name_cn: str
    description: Optional[str] = None
    sort_order: int

    class Config:
        from_attributes = True

class PropertyTagCreate(BaseModel):
    property_id: str
    tag_id: str

class EntityTemplateCreate(BaseModel):
    id: Optional[str] = None
    code: str
    name_cn: str
    category_id: str
    description: Optional[str] = None
    metadata_json: Optional[Any] = None

class EntityTemplateResponse(BaseModel):
    id: str
    code: str
    name_cn: str
    category_id: str
    description: Optional[str] = None
    metadata_col: Optional[Any] = None

    class Config:
        from_attributes = True

class NodeConfigCreate(BaseModel):
    id: Optional[str] = None
    entity_template_id: Optional[str] = None
    node_name: Optional[str] = None
    display_name: Optional[str] = None
    style_config: Optional[Any] = None
    metadata_json: Optional[Any] = None

class EdgeConfigCreate(BaseModel):
    id: Optional[str] = None
    relation_template_id: Optional[str] = None
    source_node_config_id: str
    target_node_config_id: str
    edge_name: Optional[str] = None
    style_config: Optional[Any] = None
    property_values: Optional[Any] = None
    metadata_json: Optional[Any] = None

class ModelCreate(BaseModel):
    code: str
    name: str
    status: str = "DRAFT"
    description: Optional[str] = None
    metadata_json: Optional[Any] = None
    nodes: List[NodeConfigCreate] = []
    edges: List[EdgeConfigCreate] = []

class NodeConfigResponse(BaseModel):
    id: str
    entity_template_id: Optional[str] = None
    node_name: Optional[str] = None
    display_name: Optional[str] = None
    style_config: Optional[Any] = None
    metadata_col: Optional[Any] = None

    class Config:
        from_attributes = True

class EdgeConfigResponse(BaseModel):
    id: str
    relation_template_id: Optional[str] = None
    source_node_config_id: str
    target_node_config_id: str
    edge_name: Optional[str] = None
    style_config: Optional[Any] = None
    property_values: Optional[Any] = None
    metadata_col: Optional[Any] = None

    class Config:
        from_attributes = True

class ModelResponse(BaseModel):
    id: str
    code: str
    name: str
    save_time: str
    status: str
    description: Optional[str] = None
    metadata_col: Optional[Any] = None

    class Config:
        from_attributes = True

class ModelDetailResponse(ModelResponse):
    nodes: List[NodeConfigResponse] = []
    edges: List[EdgeConfigResponse] = []


class GraphNodePayload(BaseModel):
    id: str
    label: str
    type: Optional[str] = None
    entity_category: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    description: Optional[str] = None
    properties: Optional[List[Any]] = []


class GraphEdgePayload(BaseModel):
    id: str
    from_id: str
    to_id: str
    label: Optional[str] = None
    arrows: Optional[str] = "to"
    dashes: Optional[bool] = False
    relation_tag_ids: Optional[List[str]] = []
    relation_category_id: Optional[str] = None
    relation_tags: Optional[List[str]] = []
    relation_category: Optional[str] = None


class EntityCategoryImportPayload(BaseModel):
    id: str
    code: Optional[str] = None
    name_cn: str
    color: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = 0
    is_active: Optional[bool] = True


class PropertyCategoryImportPayload(BaseModel):
    id: str
    code: Optional[str] = None
    name_cn: str
    color: Optional[str] = None
    sort_order: Optional[int] = 0
    is_active: Optional[bool] = True


class BusinessTagImportPayload(BaseModel):
    id: str
    code: Optional[str] = None
    name_cn: str
    color: Optional[str] = None
    icon: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = True


class RelationCategoryImportPayload(BaseModel):
    id: str
    code: Optional[str] = None
    name_cn: str
    description: Optional[str] = None
    sort_order: Optional[int] = 0


class ModelMetadataImportPayload(BaseModel):
    entity_categories: List[EntityCategoryImportPayload] = []
    property_categories: List[PropertyCategoryImportPayload] = []
    business_tags: List[BusinessTagImportPayload] = []
    relation_categories: List[RelationCategoryImportPayload] = []


class ModelImportPayload(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    status: Optional[str] = "DRAFT"
    metadata: Optional[ModelMetadataImportPayload] = None
    nodes: List[GraphNodePayload] = []
    edges: List[GraphEdgePayload] = []


class ModelExportResponse(BaseModel):
    model_id: str
    target: Literal["neo4j", "graphiti", "bundle"]
    filename: str
    content_type: str
    content: str
