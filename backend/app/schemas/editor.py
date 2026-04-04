from typing import List, Optional, Any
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
