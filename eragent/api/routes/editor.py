"""本体建模编辑器路由。"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from api.schemas.editor import (
    BusinessTagCreate,
    BusinessTagResponse,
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
    RelationCategoryResponse,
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
        color=item.color,
        icon=item.icon,
        description=item.description,
        sort_order=item.sort_order,
        is_active=item.is_active,
    )


def _model_out(item) -> ModelResponse:
    return ModelResponse(
        id=item.id,
        code=item.code,
        name=item.name,
        save_time=format_beijing_time(item.save_time),
        status=item.status,
        description=item.description,
        metadata_col=item.metadata_col,
    )


@router.get("/categories/entities", response_model=list[EntityCategoryResponse])
def list_entity_categories() -> list[EntityCategoryResponse]:
    service = _get_service()
    return [_entity_category_out(item) for item in service.list_entity_categories()]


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
    return [PropertyCategoryResponse.model_validate(item) for item in service.list_property_categories()]


@router.post("/categories/properties", response_model=PropertyCategoryResponse)
def upsert_property_category(body: PropertyCategoryCreate) -> PropertyCategoryResponse:
    service = _get_service()
    return PropertyCategoryResponse.model_validate(
        service.upsert_property_category(body.model_dump())
    )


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
    return [BusinessTagResponse.model_validate(item) for item in service.list_business_tags()]


@router.post("/tags/business", response_model=BusinessTagResponse)
def upsert_business_tag(body: BusinessTagCreate) -> BusinessTagResponse:
    service = _get_service()
    return BusinessTagResponse.model_validate(service.upsert_business_tag(body.model_dump()))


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
    return [RelationCategoryResponse.model_validate(item) for item in service.list_relation_categories()]


@router.get("/templates/entities", response_model=list[EntityTemplateResponse])
def list_entity_templates(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[EntityTemplateResponse]:
    service = _get_service()
    return [
        EntityTemplateResponse.model_validate(item)
        for item in service.list_entity_templates(skip=skip, limit=limit)
    ]


@router.post("/templates/entities", response_model=EntityTemplateResponse)
def upsert_entity_template(body: EntityTemplateCreate) -> EntityTemplateResponse:
    service = _get_service()
    return EntityTemplateResponse.model_validate(service.upsert_entity_template(body.model_dump()))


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
        nodes=[node for node in nodes],
        edges=[edge for edge in edges],
    )


@router.post("/models/{model_id}/publish", response_model=ModelExportResponse)
def publish_model(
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
