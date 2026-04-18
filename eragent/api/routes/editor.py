"""本体建模编辑器路由。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api.schemas.editor import (
    BusinessTagCreate,
    BusinessTagResponse,
    DomainResponse,
    EntityCategoryCreate,
    EntityCategoryResponse,
    EntityTemplateCreate,
    EntityTemplateResponse,
    ModelCreate,
    ModelDetailResponse,
    ModelExportResponse,
    ModelImportPayload,
    ModelResponse,
    PropertyCategoryCreate,
    PropertyCategoryResponse,
    PropertyTypeResponse,
    RelationCategoryCreate,
    RelationCategoryResponse,
    RelationTypeResponse,
)
from core.editor import EditorService, format_beijing_time

router = APIRouter(prefix="/editor", tags=["editor"])

_service: EditorService | None = None


def init_editor_service(service: EditorService) -> None:
    """由应用生命周期注入 EditorService。"""
    global _service
    _service = service


def _get_service() -> EditorService:
    if _service is None:
        raise HTTPException(status_code=503, detail="EditorService 未初始化")
    return _service


def _entity_category_out(item) -> EntityCategoryResponse:
    return EntityCategoryResponse(
        id=item.id,
        code=item.code,
        name=item.name_cn,
        name_cn=item.name_cn,
        color=getattr(item, "color", None),
        icon=getattr(item, "icon", None),
        description=item.description,
        sort_order=getattr(item, "sort_order", 0),
        is_active=getattr(item, "enabled_flag", "Y") == "Y" and getattr(item, "delete_flag", "N") != "Y",
    )


def _property_category_out(item) -> PropertyCategoryResponse:
    return PropertyCategoryResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        color=getattr(item, "color", None),
        sort_order=getattr(item, "sort_order", 0),
        is_active=getattr(item, "enabled_flag", "Y") == "Y" and getattr(item, "delete_flag", "N") != "Y",
    )


def _domain_out(item) -> DomainResponse:
    return DomainResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        description=item.description,
        is_active=getattr(item, "enabled_flag", "Y") == "Y" and getattr(item, "delete_flag", "N") != "Y",
    )


def _property_type_out(item) -> PropertyTypeResponse:
    return PropertyTypeResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        prop_cat_code=item.prop_cat_code,
        description=item.description,
        is_active=getattr(item, "enabled_flag", "Y") == "Y" and getattr(item, "delete_flag", "N") != "Y",
    )


def _business_tag_out(item) -> BusinessTagResponse:
    return BusinessTagResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name,
        color=getattr(item, "color", None),
        icon=getattr(item, "icon", None),
        description=item.description,
        is_active=getattr(item, "delete_flag", "N") != "Y",
    )


def _relation_type_out(item) -> RelationTypeResponse:
    return RelationTypeResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        rel_cat_code=item.rel_cat_code,
        description=item.description,
        cardinality=item.cardinality,
        is_transitive=getattr(item, "is_transitive", "N") == "Y",
        is_symmetric=getattr(item, "is_symmetric", "N") == "Y",
        is_active=getattr(item, "enabled_flag", "Y") == "Y" and getattr(item, "delete_flag", "N") != "Y",
    )


def _relation_category_out(item) -> RelationCategoryResponse:
    return RelationCategoryResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        description=item.description,
        sort_order=getattr(item, "sort_order", 0),
    )


def _entity_template_out(item, category_id: str) -> EntityTemplateResponse:
    return EntityTemplateResponse(
        id=item.id,
        code=item.code,
        name_cn=item.name_cn,
        category_id=category_id,
        description=item.description,
        metadata_col=None,
    )


def _model_out(item) -> ModelResponse:
    return ModelResponse(
        id=item.id,
        code=item.code,
        name=item.name,
        save_time=format_beijing_time(item.creation_date),
        status=item.status,
        description=None,
        metadata_col=None,
    )


@router.get("/categories/entities", response_model=list[EntityCategoryResponse])
def list_entity_categories() -> list[EntityCategoryResponse]:
    service = _get_service()
    return [_entity_category_out(item) for item in service.list_entity_categories()]


@router.get("/domains", response_model=list[DomainResponse])
def list_domains() -> list[DomainResponse]:
    service = _get_service()
    return [_domain_out(item) for item in service.list_domains()]


@router.post("/categories/entities", response_model=EntityCategoryResponse)
def upsert_entity_category(body: EntityCategoryCreate) -> EntityCategoryResponse:
    service = _get_service()
    item = service.upsert_entity_category(body.model_dump())
    return _entity_category_out(item)


@router.delete("/categories/entities/{category_id}")
def delete_entity_category(category_id: str) -> dict[str, bool]:
    service = _get_service()
    try:
        deleted = service.delete_entity_category(category_id)
    except ValueError as exc:
        if str(exc) == "CATEGORY_IN_USE":
            raise HTTPException(status_code=409, detail="分类仍被模板使用，无法删除") from exc
        raise
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"success": True}


@router.get("/categories/properties", response_model=list[PropertyCategoryResponse])
def list_property_categories() -> list[PropertyCategoryResponse]:
    service = _get_service()
    return [_property_category_out(item) for item in service.list_property_categories()]


@router.get("/property-types", response_model=list[PropertyTypeResponse])
def list_property_types() -> list[PropertyTypeResponse]:
    service = _get_service()
    return [_property_type_out(item) for item in service.list_property_types()]


@router.post("/categories/properties", response_model=PropertyCategoryResponse)
def upsert_property_category(body: PropertyCategoryCreate) -> PropertyCategoryResponse:
    service = _get_service()
    return _property_category_out(service.upsert_property_category(body.model_dump()))


@router.delete("/categories/properties/{category_id}")
def delete_property_category(category_id: str) -> dict[str, bool]:
    service = _get_service()
    deleted = service.delete_property_category(category_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Category not found")
    return {"success": True}


@router.get("/tags/business", response_model=list[BusinessTagResponse])
def list_business_tags() -> list[BusinessTagResponse]:
    service = _get_service()
    return [_business_tag_out(item) for item in service.list_business_tags()]


@router.post("/tags/business", response_model=BusinessTagResponse)
def upsert_business_tag(body: BusinessTagCreate) -> BusinessTagResponse:
    service = _get_service()
    return _business_tag_out(service.upsert_business_tag(body.model_dump()))


@router.delete("/tags/business/{tag_id}")
def delete_business_tag(tag_id: str) -> dict[str, bool]:
    service = _get_service()
    deleted = service.delete_business_tag(tag_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Tag not found")
    return {"success": True}


@router.get("/categories/relations", response_model=list[RelationCategoryResponse])
def list_relation_categories() -> list[RelationCategoryResponse]:
    service = _get_service()
    return [_relation_category_out(item) for item in service.list_relation_categories()]


@router.get("/relation-types", response_model=list[RelationTypeResponse])
def list_relation_types() -> list[RelationTypeResponse]:
    service = _get_service()
    return [_relation_type_out(item) for item in service.list_relation_types()]


@router.post("/categories/relations", response_model=RelationCategoryResponse)
def upsert_relation_category(body: RelationCategoryCreate) -> RelationCategoryResponse:
    service = _get_service()
    return _relation_category_out(service.upsert_relation_category(body.model_dump()))


@router.get("/templates/entities", response_model=list[EntityTemplateResponse])
def list_entity_templates(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[EntityTemplateResponse]:
    service = _get_service()
    categories = {item.code: item.id for item in service.list_entity_categories()}
    return [
        _entity_template_out(item, categories.get(item.ent_cat_code, "concept"))
        for item in service.list_entity_templates(skip=skip, limit=limit)
    ]


@router.post("/templates/entities", response_model=EntityTemplateResponse)
def upsert_entity_template(body: EntityTemplateCreate) -> EntityTemplateResponse:
    service = _get_service()
    item = service.upsert_entity_template(body.model_dump())
    categories = {category.code: category.id for category in service.list_entity_categories()}
    return _entity_template_out(item, categories.get(item.ent_cat_code, "concept"))


@router.delete("/templates/entities/{template_id}")
def delete_entity_template(template_id: str) -> dict[str, bool]:
    service = _get_service()
    deleted = service.delete_entity_template(template_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"success": True}


@router.post("/models", response_model=ModelResponse)
def save_model(body: ModelCreate) -> ModelResponse:
    service = _get_service()
    return _model_out(service.save_model(body.model_dump()))


@router.get("/models", response_model=list[ModelResponse])
def list_models(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
) -> list[ModelResponse]:
    service = _get_service()
    return [_model_out(item) for item in service.list_models(skip=skip, limit=limit)]


@router.get("/models/{model_id}", response_model=ModelDetailResponse)
def get_model(model_id: str) -> ModelDetailResponse:
    service = _get_service()
    model, nodes, edges = service.get_model_detail(model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="Model not found")
    return ModelDetailResponse(
        **_model_out(model).model_dump(),
        nodes=[
            {
                "id": node["id"],
                "entity_template_id": node.get("entity_template_id"),
                "node_name": node.get("node_name"),
                "display_name": node.get("display_name"),
                "style_config": node.get("style_config") or {},
                "metadata_col": node.get("metadata_json") or {},
            }
            for node in nodes
        ],
        edges=[
            {
                "id": edge["id"],
                "relation_template_id": edge.get("relation_template_id"),
                "source_node_config_id": edge.get("source_node_config_id"),
                "target_node_config_id": edge.get("target_node_config_id"),
                "edge_name": edge.get("edge_name"),
                "style_config": edge.get("style_config") or {},
                "property_values": edge.get("property_values") or {},
                "metadata_col": edge.get("metadata_json") or {},
            }
            for edge in edges
        ],
    )


@router.post("/publish", response_model=ModelExportResponse)
def publish_current_model(body: ModelCreate) -> ModelExportResponse:
    service = _get_service()
    model, filename, cypher = service.publish_current_snapshot(body.model_dump())
    return ModelExportResponse(
        model_id=model.id,
        target="neo4j",
        filename=filename,
        content_type="text/plain",
        content=cypher,
    )


@router.post("/models/{model_id}/publish", response_model=ModelExportResponse)
def publish_saved_model(
    model_id: str,
    target: str = Query(default="neo4j"),
) -> ModelExportResponse:
    normalized_target = target.lower()
    if normalized_target != "neo4j":
        raise HTTPException(status_code=400, detail="publish only supports neo4j")
    service = _get_service()
    try:
        model, filename, cypher = service.publish_neo4j(model_id)
    except ValueError as exc:
        if str(exc) == "MODEL_NOT_FOUND":
            raise HTTPException(status_code=404, detail="Model not found") from exc
        raise
    return ModelExportResponse(
        model_id=model.id,
        target="neo4j",
        filename=filename,
        content_type="text/plain",
        content=cypher,
    )


@router.get("/models/{model_id}/export", response_model=ModelExportResponse)
def export_model(
    model_id: str,
    target: str = Query(default="bundle"),
) -> ModelExportResponse:
    if target.lower() != "bundle":
        raise HTTPException(status_code=400, detail="export only supports bundle")
    service = _get_service()
    try:
        model, content = service.export_bundle(model_id)
    except ValueError as exc:
        if str(exc) == "MODEL_NOT_FOUND":
            raise HTTPException(status_code=404, detail="Model not found") from exc
        raise
    return ModelExportResponse(
        model_id=model.id,
        target="bundle",
        filename=f"{model.code or model.id}.bundle.json",
        content_type="application/json",
        content=content,
    )


@router.post("/models/import", response_model=ModelResponse)
def import_model(body: ModelImportPayload) -> ModelResponse:
    service = _get_service()
    return _model_out(service.import_model(body.model_dump()))
