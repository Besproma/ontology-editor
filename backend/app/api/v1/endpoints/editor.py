from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta
import uuid

from app.db.database import get_db
from app.models.template_models import EntityTemplate
from app.models.metadata_models import EntityCategory, PropertyCategory, BusinessTag, PropertyTag
from app.models.config_models import Model, NodeConfig, EdgeConfig
from app.schemas.editor import (
    EntityTemplateResponse,
    EntityTemplateCreate,
    ModelCreate,
    ModelResponse,
    ModelDetailResponse,
    PropertyCategoryCreate,
    PropertyCategoryResponse,
    BusinessTagCreate,
    BusinessTagResponse,
    PropertyTagCreate
)

router = APIRouter()

BEIJING_TIME_OFFSET = timedelta(hours=8)


def format_beijing_time(dt) -> str:
    return (dt + BEIJING_TIME_OFFSET).strftime("%Y-%m-%d %H:%M:%S")

@router.get("/categories/entities")
def get_entity_categories(
    db: Session = Depends(get_db),
) -> Any:
    """
    Retrieve entity categories.
    """
    categories = db.query(EntityCategory).filter(EntityCategory.is_active).order_by(EntityCategory.sort_order).all()
    return [
        {
            "id": cat.id,
            "name": cat.name_cn,
            "code": cat.code,
            "color": cat.color,
            "icon": cat.icon,
            "description": cat.description
        }
        for cat in categories
    ]

@router.get("/templates/entities", response_model=List[EntityTemplateResponse])
def get_entity_templates(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
) -> Any:
    """
    Retrieve entity templates with their properties.
    """
    templates = db.query(EntityTemplate).filter(EntityTemplate.is_active).offset(skip).limit(limit).all()
    return templates

@router.post("/templates/entities", response_model=EntityTemplateResponse)
def create_entity_template(
    *,
    db: Session = Depends(get_db),
    template_in: EntityTemplateCreate,
) -> Any:
    """
    Create or update an entity template.
    """
    template_id = template_in.id or str(uuid.uuid4())

    # Check if exists for update
    existing = db.query(EntityTemplate).filter(EntityTemplate.id == template_id).first()
    if existing:
        existing.name_cn = template_in.name_cn
        existing.category_id = template_in.category_id
        existing.description = template_in.description
        existing.metadata_col = template_in.metadata_json
        db.commit()
        db.refresh(existing)
        return existing

    db_template = EntityTemplate(
        id=template_id,
        code=template_in.code,
        name_cn=template_in.name_cn,
        category_id=template_in.category_id,
        description=template_in.description,
        metadata_col=template_in.metadata_json,
        is_active=True
    )
    db.add(db_template)
    db.commit()
    db.refresh(db_template)
    return db_template

@router.delete("/templates/entities/{template_id}")
def delete_entity_template(
    *,
    db: Session = Depends(get_db),
    template_id: str,
) -> Any:
    """
    Delete (soft delete) an entity template.
    """
    template = db.query(EntityTemplate).filter(EntityTemplate.id == template_id).first()
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")

    template.is_active = False
    db.commit()
    return {"success": True}

@router.post("/models", response_model=ModelResponse)
def create_model(
    *,
    db: Session = Depends(get_db),
    model_in: ModelCreate,
) -> Any:
    """
    保存模型的当前状态，按时间创建历史记录。
    自动清理旧记录，只保留最近10次保存。
    """
    # 创建新的保存记录
    model_id = str(uuid.uuid4())

    db_model = Model(
        id=model_id,
        code=model_in.code,
        name=model_in.name,
        status=model_in.status,
        description=model_in.description,
        metadata_col=model_in.metadata_json
    )
    db.add(db_model)

    # 清理旧记录 - 只保留最近10次
    old_saves = db.query(Model).order_by(
        Model.save_time.desc()
    ).offset(10).all()

    for old_model in old_saves:
        # 删除关联的节点和边
        db.query(NodeConfig).filter(NodeConfig.model_id == old_model.id).delete()
        db.query(EdgeConfig).filter(EdgeConfig.model_id == old_model.id).delete()
        db.delete(old_model)
    

    # Process nodes map for edges foreign keys
    node_id_map = {} # client_id -> server_id

    # Add nodes
    for node_in in model_in.nodes:
        node_id = str(uuid.uuid4())
        # Store mapping if client provided an id
        if node_in.id:
            node_id_map[node_in.id] = node_id

        db_node = NodeConfig(
            id=node_id,
            model_id=model_id,
            entity_template_id=node_in.entity_template_id,
            node_name=node_in.node_name,
            display_name=node_in.display_name,
            style_config=node_in.style_config,
            metadata_col=node_in.metadata_json
        )
        db.add(db_node)

    # Add edges
    for edge_in in model_in.edges:
        # Resolve real IDs from map or use provided
        src_id = node_id_map.get(edge_in.source_node_config_id, edge_in.source_node_config_id)
        tgt_id = node_id_map.get(edge_in.target_node_config_id, edge_in.target_node_config_id)

        db_edge = EdgeConfig(
            id=str(uuid.uuid4()),
            model_id=model_id,
            relation_template_id=edge_in.relation_template_id,
            source_node_config_id=src_id,
            target_node_config_id=tgt_id,
            edge_name=edge_in.edge_name,
            style_config=edge_in.style_config,
            property_values=edge_in.property_values,
            metadata_col=edge_in.metadata_json
        )
        db.add(db_edge)

    db.commit()
    db.refresh(db_model)

    # 格式化返回
    return {
        "id": db_model.id,
        "code": db_model.code,
        "name": db_model.name,
        "save_time": format_beijing_time(db_model.save_time),
        "status": db_model.status,
    }

@router.get("/models/{model_id}", response_model=ModelDetailResponse)
def get_model(
    *,
    db: Session = Depends(get_db),
    model_id: str,
) -> Any:
    """
    获取指定ID的历史保存记录，包含节点和边。
    """
    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    nodes = db.query(NodeConfig).filter(NodeConfig.model_id == model_id).all()
    edges = db.query(EdgeConfig).filter(EdgeConfig.model_id == model_id).all()

    return ModelDetailResponse(
        id=model.id,
        code=model.code,
        name=model.name,
        save_time=format_beijing_time(model.save_time),
        status=model.status,
        description=model.description,
        metadata_col=model.metadata_col,
        nodes=nodes,
        edges=edges
    )

@router.get("/models")
def get_models(
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 10,
) -> Any:
    """
    获取所有历史保存记录，按保存时间倒序排列。
    """
    models = db.query(Model).order_by(Model.save_time.desc()).offset(skip).limit(limit).all()
    return [
        {
            "id": m.id,
            "code": getattr(m, 'code', m.id),
            "name": getattr(m, 'name', format_beijing_time(m.save_time)),
            "save_time": format_beijing_time(m.save_time),
            "status": getattr(m, 'status', 'DRAFT'),
        }
        for m in models
    ]

# ============ 属性分类 API ============

@router.get("/categories/properties", response_model=List[PropertyCategoryResponse])
def get_property_categories(
    db: Session = Depends(get_db),
) -> Any:
    """
    获取所有属性分类
    """
    categories = db.query(PropertyCategory).filter(
        PropertyCategory.is_active == True
    ).order_by(PropertyCategory.sort_order).all()
    return categories

@router.post("/categories/properties", response_model=PropertyCategoryResponse)
def create_property_category(
    *,
    db: Session = Depends(get_db),
    category_in: PropertyCategoryCreate,
) -> Any:
    """
    创建或更新属性分类
    """
    category_id = category_in.id or str(uuid.uuid4())

    # Check if exists for update
    existing = db.query(PropertyCategory).filter(PropertyCategory.id == category_id).first()
    if existing:
        existing.code = category_in.code
        existing.name_cn = category_in.name_cn
        existing.color = category_in.color
        existing.sort_order = category_in.sort_order
        existing.is_active = category_in.is_active
        db.commit()
        db.refresh(existing)
        return existing

    db_category = PropertyCategory(
        id=category_id,
        code=category_in.code,
        name_cn=category_in.name_cn,
        color=category_in.color,
        sort_order=category_in.sort_order,
        is_active=category_in.is_active
    )
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category

@router.delete("/categories/properties/{category_id}")
def delete_property_category(
    *,
    db: Session = Depends(get_db),
    category_id: str,
) -> Any:
    """
    删除（软删除）属性分类
    """
    category = db.query(PropertyCategory).filter(PropertyCategory.id == category_id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    category.is_active = False
    db.commit()
    return {"success": True}

# ============ 业务标签 API ============

@router.get("/tags/business", response_model=List[BusinessTagResponse])
def get_business_tags(
    db: Session = Depends(get_db),
) -> Any:
    """
    获取所有业务标签
    """
    tags = db.query(BusinessTag).filter(
        BusinessTag.is_active == True
    ).all()
    return tags

@router.post("/tags/business", response_model=BusinessTagResponse)
def create_business_tag(
    *,
    db: Session = Depends(get_db),
    tag_in: BusinessTagCreate,
) -> Any:
    """
    创建或更新业务标签
    """
    tag_id = tag_in.id or str(uuid.uuid4())

    # Check if exists for update
    existing = db.query(BusinessTag).filter(BusinessTag.id == tag_id).first()
    if existing:
        existing.code = tag_in.code
        existing.name_cn = tag_in.name_cn
        existing.color = tag_in.color
        existing.icon = tag_in.icon
        existing.description = tag_in.description
        existing.is_active = tag_in.is_active
        db.commit()
        db.refresh(existing)
        return existing

    db_tag = BusinessTag(
        id=tag_id,
        code=tag_in.code,
        name_cn=tag_in.name_cn,
        color=tag_in.color,
        icon=tag_in.icon,
        description=tag_in.description,
        is_active=tag_in.is_active
    )
    db.add(db_tag)
    db.commit()
    db.refresh(db_tag)
    return db_tag

@router.delete("/tags/business/{tag_id}")
def delete_business_tag(
    *,
    db: Session = Depends(get_db),
    tag_id: str,
) -> Any:
    """
    删除（软删除）业务标签
    """
    tag = db.query(BusinessTag).filter(BusinessTag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    tag.is_active = False
    db.commit()
    return {"success": True}

# ============ 属性-标签关联 API ============

@router.post("/properties/{property_id}/tags")
def add_property_tag(
    *,
    db: Session = Depends(get_db),
    property_id: str,
    tag_in: PropertyTagCreate,
) -> Any:
    """
    为属性添加标签
    """
    # Check if already exists
    existing = db.query(PropertyTag).filter(
        PropertyTag.property_id == property_id,
        PropertyTag.tag_id == tag_in.tag_id
    ).first()

    if existing:
        return {"success": True, "message": "Tag already exists"}

    db_property_tag = PropertyTag(
        property_id=property_id,
        tag_id=tag_in.tag_id
    )
    db.add(db_property_tag)
    db.commit()
    return {"success": True}

@router.delete("/properties/{property_id}/tags/{tag_id}")
def remove_property_tag(
    *,
    db: Session = Depends(get_db),
    property_id: str,
    tag_id: str,
) -> Any:
    """
    移除属性的标签
    """
    property_tag = db.query(PropertyTag).filter(
        PropertyTag.property_id == property_id,
        PropertyTag.tag_id == tag_id
    ).first()

    if not property_tag:
        raise HTTPException(status_code=404, detail="Property tag not found")

    db.delete(property_tag)
    db.commit()
    return {"success": True}

@router.get("/properties/{property_id}/tags")
def get_property_tags(
    *,
    db: Session = Depends(get_db),
    property_id: str,
) -> Any:
    """
    获取属性的所有标签
    """
    property_tags = db.query(PropertyTag).filter(
        PropertyTag.property_id == property_id
    ).all()

    tag_ids = [pt.tag_id for pt in property_tags]
    tags = db.query(BusinessTag).filter(
        BusinessTag.id.in_(tag_ids),
        BusinessTag.is_active == True
    ).all()

    return tags
