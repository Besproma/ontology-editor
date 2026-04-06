from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta
import uuid
import json

from app.db.database import get_db
from app.models.template_models import EntityTemplate, RelationTemplate
from app.models.metadata_models import EntityCategory, PropertyCategory, BusinessTag, PropertyTag, RelationCategory
from app.models.config_models import Model, NodeConfig, EdgeConfig
from app.services.model_exchange_service import (
    build_neo4j_cypher,
    build_graphiti_episodes,
    build_model_bundle,
)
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
    RelationCategoryResponse,
    PropertyTagCreate,
    ModelExportResponse,
    ModelImportPayload,
)

router = APIRouter()

BEIJING_TIME_OFFSET = timedelta(hours=8)


def format_beijing_time(dt) -> str:
    return (dt + BEIJING_TIME_OFFSET).strftime("%Y-%m-%d %H:%M:%S")


def serialize_entity_category(category: EntityCategory) -> dict[str, Any]:
    return {
        "id": category.id,
        "code": category.code,
        "name_cn": category.name_cn,
        "color": category.color,
        "icon": category.icon,
        "description": category.description,
        "sort_order": category.sort_order,
        "is_active": category.is_active,
    }


def serialize_property_category(category: PropertyCategory) -> dict[str, Any]:
    return {
        "id": category.id,
        "code": category.code,
        "name_cn": category.name_cn,
        "color": category.color,
        "sort_order": category.sort_order,
        "is_active": category.is_active,
    }


def serialize_business_tag(tag: BusinessTag) -> dict[str, Any]:
    return {
        "id": tag.id,
        "code": tag.code,
        "name_cn": tag.name_cn,
        "color": tag.color,
        "icon": tag.icon,
        "description": tag.description,
        "is_active": tag.is_active,
    }


def serialize_relation_category(category: RelationCategory) -> dict[str, Any]:
    return {
        "id": category.id,
        "code": category.code,
        "name_cn": category.name_cn,
        "description": category.description,
        "sort_order": category.sort_order,
    }


def build_relation_type_map(edges: list[EdgeConfig], db: Session) -> dict[str, str]:
    relation_template_ids = sorted(
        {
            edge.relation_template_id
            for edge in edges
            if isinstance(edge.relation_template_id, str) and edge.relation_template_id
        }
    )
    if not relation_template_ids:
        return {}

    relation_templates = (
        db.query(RelationTemplate)
        .filter(RelationTemplate.id.in_(relation_template_ids))
        .all()
    )
    return {
        template.id: (
            template.neo4j_relationship_type
            or template.relation_type_code
            or template.code
            or template.name_cn
        )
        for template in relation_templates
    }


def sync_import_metadata(db: Session, metadata: Any) -> None:
    if not metadata:
        return

    for item in metadata.entity_categories:
        existing = db.query(EntityCategory).filter(EntityCategory.id == item.id).first()
        payload = {
            "code": item.code or item.id,
            "name_cn": item.name_cn,
            "color": item.color,
            "icon": item.icon,
            "description": item.description,
            "sort_order": item.sort_order or 0,
            "is_active": True if item.is_active is None else item.is_active,
        }
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(EntityCategory(id=item.id, **payload))

    for item in metadata.property_categories:
        existing = db.query(PropertyCategory).filter(PropertyCategory.id == item.id).first()
        payload = {
            "code": item.code or item.id,
            "name_cn": item.name_cn,
            "color": item.color,
            "sort_order": item.sort_order or 0,
            "is_active": True if item.is_active is None else item.is_active,
        }
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(PropertyCategory(id=item.id, **payload))

    for item in metadata.business_tags:
        existing = db.query(BusinessTag).filter(BusinessTag.id == item.id).first()
        payload = {
            "code": item.code or item.id,
            "name_cn": item.name_cn,
            "color": item.color,
            "icon": item.icon,
            "description": item.description,
            "is_active": True if item.is_active is None else item.is_active,
        }
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(BusinessTag(id=item.id, **payload))

    for item in metadata.relation_categories:
        existing = db.query(RelationCategory).filter(RelationCategory.id == item.id).first()
        payload = {
            "code": item.code or item.id,
            "name_cn": item.name_cn,
            "description": item.description,
            "sort_order": item.sort_order or 0,
        }
        if existing:
            for key, value in payload.items():
                setattr(existing, key, value)
        else:
            db.add(RelationCategory(id=item.id, **payload))


def normalize_import_properties(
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

        category_id = normalized.get("categoryId")
        if isinstance(category_id, str) and category_id in property_category_name_to_id:
            normalized["categoryId"] = property_category_name_to_id[category_id]
        elif not category_id:
            category_name = normalized.pop("category", None)
            if isinstance(category_name, str) and category_name:
                normalized["categoryId"] = property_category_name_to_id.get(category_name, category_name)

        tag_ids = normalized.get("tagIds")
        if isinstance(tag_ids, list):
            normalized["tagIds"] = [
                business_tag_name_to_id.get(tag, tag)
                for tag in tag_ids
                if isinstance(tag, str) and tag
            ]
        else:
            tag_names = normalized.pop("tags", None)
            if isinstance(tag_names, list):
                normalized["tagIds"] = [
                    business_tag_name_to_id.get(tag, tag)
                    for tag in tag_names
                    if isinstance(tag, str) and tag
                ]

        normalized_properties.append(normalized)

    return normalized_properties


def normalize_relation_category_id(
    raw_value: Any,
    relation_category_name_to_id: dict[str, str],
) -> Any:
    if not isinstance(raw_value, str) or not raw_value:
        return raw_value
    return relation_category_name_to_id.get(raw_value, raw_value)


def normalize_entity_category_id(
    raw_value: Any,
    entity_category_name_to_id: dict[str, str],
) -> str:
    if not isinstance(raw_value, str) or not raw_value:
        return "concept"
    return entity_category_name_to_id.get(raw_value, raw_value)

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


@router.get("/categories/relations", response_model=List[RelationCategoryResponse])
def get_relation_categories(
    db: Session = Depends(get_db),
) -> Any:
    """
    获取关系分类字典。
    """
    return db.query(RelationCategory).order_by(RelationCategory.sort_order).all()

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


@router.post("/models/{model_id}/publish", response_model=ModelExportResponse)
def publish_model(
    *,
    db: Session = Depends(get_db),
    model_id: str,
    target: str = "neo4j",
) -> Any:
    """
    发布模型：生成可导入 Neo4j / Graphiti 的发布文件，并将状态置为 PUBLISHED。
    """
    target = target.lower()
    if target not in {"neo4j", "graphiti"}:
        raise HTTPException(status_code=400, detail="target must be one of: neo4j, graphiti")

    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    nodes = db.query(NodeConfig).filter(NodeConfig.model_id == model_id).all()
    edges = db.query(EdgeConfig).filter(EdgeConfig.model_id == model_id).all()

    entity_categories = db.query(EntityCategory).filter(EntityCategory.is_active == True).order_by(EntityCategory.sort_order).all()
    property_categories = db.query(PropertyCategory).filter(PropertyCategory.is_active == True).order_by(PropertyCategory.sort_order).all()
    business_tags = db.query(BusinessTag).filter(BusinessTag.is_active == True).all()
    relation_categories = db.query(RelationCategory).order_by(RelationCategory.sort_order).all()
    entity_category_map = {c.id: c.name_cn for c in entity_categories}
    property_category_map = {c.id: c.name_cn for c in property_categories}
    business_tag_map = {t.id: t.name_cn for t in business_tags}
    relation_category_map = {c.id: c.name_cn for c in relation_categories}
    relation_type_map = build_relation_type_map(edges, db)

    if target == "neo4j":
        publish_content = build_neo4j_cypher(
            model.name,
            nodes,
            edges,
            entity_category_map=entity_category_map,
            property_category_map=property_category_map,
            business_tag_map=business_tag_map,
            relation_category_map=relation_category_map,
            relation_type_map=relation_type_map,
        )
        filename = f"{model.code or model.id}.cypher"
        content_type = "text/plain"
    else:
        episodes = build_graphiti_episodes(
            model.name,
            nodes,
            edges,
            entity_category_map=entity_category_map,
            property_category_map=property_category_map,
            business_tag_map=business_tag_map,
            relation_category_map=relation_category_map,
        )
        publish_content = json.dumps({"episodes": episodes}, ensure_ascii=False, indent=2)
        filename = f"{model.code or model.id}.graphiti.json"
        content_type = "application/json"

    metadata = model.metadata_col or {}
    metadata["publish_target"] = target
    metadata["publish_filename"] = filename
    metadata["export_format"] = target
    if target == "neo4j":
        metadata["generated_cypher"] = publish_content
    model.metadata_col = metadata
    model.status = "PUBLISHED"
    db.commit()
    return ModelExportResponse(
        model_id=model.id,
        target=target,
        filename=filename,
        content_type=content_type,
        content=publish_content,
    )


@router.get("/models/{model_id}/export", response_model=ModelExportResponse)
def export_model(
    *,
    db: Session = Depends(get_db),
    model_id: str,
    target: str = "bundle",
) -> Any:
    """
    导出模型（系统迁移）：仅支持 bundle。
    """
    target = target.lower()
    if target != "bundle":
        raise HTTPException(status_code=400, detail="export only supports bundle; use publish for neo4j/graphiti")

    model = db.query(Model).filter(Model.id == model_id).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    nodes = db.query(NodeConfig).filter(NodeConfig.model_id == model_id).all()
    edges = db.query(EdgeConfig).filter(EdgeConfig.model_id == model_id).all()
    entity_categories = db.query(EntityCategory).filter(EntityCategory.is_active == True).order_by(EntityCategory.sort_order).all()
    property_categories = db.query(PropertyCategory).filter(PropertyCategory.is_active == True).order_by(PropertyCategory.sort_order).all()
    business_tags = db.query(BusinessTag).filter(BusinessTag.is_active == True).all()
    relation_categories = db.query(RelationCategory).order_by(RelationCategory.sort_order).all()
    entity_category_map = {c.id: c.name_cn for c in entity_categories}
    property_category_map = {c.id: c.name_cn for c in property_categories}
    business_tag_map = {t.id: t.name_cn for t in business_tags}
    relation_category_map = {c.id: c.name_cn for c in relation_categories}
    relation_type_map = build_relation_type_map(edges, db)

    bundle = build_model_bundle(
        model,
        nodes,
        edges,
        entity_category_map=entity_category_map,
        property_category_map=property_category_map,
        business_tag_map=business_tag_map,
        relation_category_map=relation_category_map,
        relation_type_map=relation_type_map,
        metadata_catalogs={
            "entity_categories": [serialize_entity_category(c) for c in entity_categories],
            "property_categories": [serialize_property_category(c) for c in property_categories],
            "business_tags": [serialize_business_tag(t) for t in business_tags],
            "relation_categories": [serialize_relation_category(c) for c in relation_categories],
        },
    )
    return ModelExportResponse(
        model_id=model.id,
        target="bundle",
        filename=f"{model.code or model.id}.bundle.json",
        content_type="application/json",
        content=json.dumps(bundle, ensure_ascii=False, indent=2),
    )


@router.post("/models/import")
def import_model(
    *,
    db: Session = Depends(get_db),
    payload: ModelImportPayload,
) -> Any:
    """
    导入模型（来自导出 bundle 或前端简化格式），并创建一条新的历史记录。
    """
    model_id = str(uuid.uuid4())
    model_code = payload.code or f"import-{model_id[:8]}"
    model_name = payload.name or f"导入模型-{model_id[:8]}"

    db_model = Model(
        id=model_id,
        code=model_code,
        name=model_name,
        status=payload.status or "DRAFT",
        metadata_col={"imported": True},
    )
    db.add(db_model)

    sync_import_metadata(db, payload.metadata)
    db.flush()

    entity_category_name_to_id = {
        item.name_cn: item.id
        for item in db.query(EntityCategory).filter(EntityCategory.is_active == True).all()
    }
    property_category_name_to_id = {
        item.name_cn: item.id
        for item in db.query(PropertyCategory).filter(PropertyCategory.is_active == True).all()
    }
    business_tag_name_to_id = {
        item.name_cn: item.id
        for item in db.query(BusinessTag).filter(BusinessTag.is_active == True).all()
    }
    relation_category_name_to_id = {
        item.name_cn: item.id
        for item in db.query(RelationCategory).all()
    }

    node_id_map: dict[str, str] = {}
    for node_in in payload.nodes:
        node_uuid = str(uuid.uuid4())
        node_id_map[node_in.id] = node_uuid
        db_node = NodeConfig(
            id=node_uuid,
            model_id=model_id,
            node_name=node_in.label,
            display_name=node_in.label,
            style_config={"x": node_in.x, "y": node_in.y} if node_in.x is not None or node_in.y is not None else {},
            metadata_col={
                "type": normalize_entity_category_id(node_in.type or node_in.entity_category, entity_category_name_to_id),
                "description": node_in.description or "",
                "properties": normalize_import_properties(
                    node_in.properties or [],
                    property_category_name_to_id,
                    business_tag_name_to_id,
                ),
            },
        )
        db.add(db_node)

    for edge_in in payload.edges:
        src_id = node_id_map.get(edge_in.from_id, edge_in.from_id)
        tgt_id = node_id_map.get(edge_in.to_id, edge_in.to_id)
        db_edge = EdgeConfig(
            id=str(uuid.uuid4()),
            model_id=model_id,
            source_node_config_id=src_id,
            target_node_config_id=tgt_id,
            edge_name=edge_in.label or "新关系",
            style_config={"arrows": edge_in.arrows or "to", "dashes": edge_in.dashes or False},
            property_values={},
            metadata_col={
                "relationTagIds": (
                    edge_in.relation_tag_ids
                    or edge_in.relation_tags
                    or ([edge_in.label] if edge_in.label else ["RELATED_TO"])
                ),
                "relationCategoryId": normalize_relation_category_id(
                    edge_in.relation_category_id or edge_in.relation_category,
                    relation_category_name_to_id,
                ),
            },
        )
        db.add(db_edge)

    # 保持历史记录只保留最近10次
    old_saves = db.query(Model).order_by(Model.save_time.desc()).offset(10).all()
    for old_model in old_saves:
        db.query(NodeConfig).filter(NodeConfig.model_id == old_model.id).delete()
        db.query(EdgeConfig).filter(EdgeConfig.model_id == old_model.id).delete()
        db.delete(old_model)

    db.commit()
    db.refresh(db_model)
    return {
        "id": db_model.id,
        "code": db_model.code,
        "name": db_model.name,
        "status": db_model.status,
        "save_time": format_beijing_time(db_model.save_time),
    }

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
