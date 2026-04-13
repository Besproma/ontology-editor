"""本体建模编辑器应用服务。"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from core.editor.exporters import build_model_bundle, build_neo4j_cypher, dumps_bundle
from core.editor.models import (
    EditorBusinessTag,
    EditorEntityCategory,
    EditorEntityTemplate,
    EditorModel,
    EditorPropertyCategory,
    EditorRelationCategory,
)
from core.editor.repository import EditorExportContext, EditorRepository

_BEIJING_TZ = ZoneInfo("Asia/Shanghai")


def format_beijing_time(dt: datetime | None) -> str:
    """格式化北京时间。"""
    if dt is None:
        return ""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_BEIJING_TZ).strftime("%Y-%m-%d %H:%M:%S")


class EditorService:
    """Editor 领域服务。"""

    def __init__(self, repository: EditorRepository) -> None:
        self._repo = repository

    def ensure_baseline_catalogs(self) -> None:
        self._repo.ensure_baseline_catalogs()

    # ------------------------------------------------------------------
    # Metadata
    # ------------------------------------------------------------------

    def list_entity_categories(self) -> list[EditorEntityCategory]:
        return self._repo.list_entity_categories()

    def upsert_entity_category(self, payload: dict[str, object]) -> EditorEntityCategory:
        return self._repo.upsert_entity_category(payload)

    def delete_entity_category(self, category_id: str) -> bool:
        return self._repo.deactivate_entity_category(category_id)

    def list_property_categories(self) -> list[EditorPropertyCategory]:
        return self._repo.list_property_categories()

    def upsert_property_category(self, payload: dict[str, object]) -> EditorPropertyCategory:
        return self._repo.upsert_property_category(payload)

    def delete_property_category(self, category_id: str) -> bool:
        return self._repo.deactivate_property_category(category_id)

    def list_business_tags(self) -> list[EditorBusinessTag]:
        return self._repo.list_business_tags()

    def upsert_business_tag(self, payload: dict[str, object]) -> EditorBusinessTag:
        return self._repo.upsert_business_tag(payload)

    def delete_business_tag(self, tag_id: str) -> bool:
        return self._repo.deactivate_business_tag(tag_id)

    def list_relation_categories(self) -> list[EditorRelationCategory]:
        return self._repo.list_relation_categories()

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def list_entity_templates(self, skip: int = 0, limit: int = 100) -> list[EditorEntityTemplate]:
        return self._repo.list_entity_templates(skip=skip, limit=limit)

    def upsert_entity_template(self, payload: dict[str, object]) -> EditorEntityTemplate:
        return self._repo.upsert_entity_template(payload)

    def delete_entity_template(self, template_id: str) -> bool:
        return self._repo.deactivate_entity_template(template_id)

    # ------------------------------------------------------------------
    # Models
    # ------------------------------------------------------------------

    def list_models(self, skip: int = 0, limit: int = 10) -> list[EditorModel]:
        return self._repo.list_models(skip=skip, limit=limit)

    def save_model(self, payload: dict[str, object]) -> EditorModel:
        return self._repo.create_model_snapshot(payload)

    def get_model_detail(self, model_id: str):
        return self._repo.get_model_detail(model_id)

    def import_model(self, payload: dict[str, object]) -> EditorModel:
        return self._repo.create_imported_model(payload)

    def export_bundle(self, model_id: str) -> tuple[EditorModel, str]:
        context = self._get_export_context_or_raise(model_id)
        maps = self._build_catalog_maps(context)
        bundle = build_model_bundle(
            context.model,
            context.nodes,
            context.edges,
            entity_category_map=maps["entity_category_map"],
            property_category_map=maps["property_category_map"],
            business_tag_map=maps["business_tag_map"],
            relation_category_map=maps["relation_category_map"],
            relation_type_map={},
            metadata_catalogs=self._serialize_metadata_catalogs(context),
        )
        return context.model, dumps_bundle(bundle)

    def publish_neo4j(self, model_id: str) -> tuple[EditorModel, str, str]:
        context = self._get_export_context_or_raise(model_id)
        maps = self._build_catalog_maps(context)
        cypher = build_neo4j_cypher(
            context.model.name,
            context.nodes,
            context.edges,
            entity_category_map=maps["entity_category_map"],
            property_category_map=maps["property_category_map"],
            business_tag_map=maps["business_tag_map"],
            relation_category_map=maps["relation_category_map"],
            relation_type_map={},
        )
        filename = f"{context.model.code or context.model.id}.cypher"
        model = self._repo.update_model_publication(
            model_id,
            target="neo4j",
            filename=filename,
            export_format="neo4j",
            generated_cypher=cypher,
        )
        if model is None:
            raise ValueError("MODEL_NOT_FOUND")
        return model, filename, cypher

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _get_export_context_or_raise(self, model_id: str) -> EditorExportContext:
        context = self._repo.get_export_context(model_id)
        if context is None:
            raise ValueError("MODEL_NOT_FOUND")
        return context

    def _build_catalog_maps(self, context: EditorExportContext) -> dict[str, dict[str, str]]:
        return {
            "entity_category_map": {item.id: item.name_cn for item in context.entity_categories},
            "property_category_map": {item.id: item.name_cn for item in context.property_categories},
            "business_tag_map": {item.id: item.name_cn for item in context.business_tags},
            "relation_category_map": {item.id: item.name_cn for item in context.relation_categories},
        }

    def _serialize_metadata_catalogs(self, context: EditorExportContext) -> dict[str, list[dict[str, object]]]:
        return {
            "entity_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "color": item.color,
                    "icon": item.icon,
                    "description": item.description,
                    "sort_order": item.sort_order,
                    "is_active": item.is_active,
                }
                for item in context.entity_categories
            ],
            "property_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "color": item.color,
                    "sort_order": item.sort_order,
                    "is_active": item.is_active,
                }
                for item in context.property_categories
            ],
            "business_tags": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "color": item.color,
                    "icon": item.icon,
                    "description": item.description,
                    "is_active": item.is_active,
                }
                for item in context.business_tags
            ],
            "relation_categories": [
                {
                    "id": item.id,
                    "code": item.code,
                    "name_cn": item.name_cn,
                    "description": item.description,
                    "sort_order": item.sort_order,
                }
                for item in context.relation_categories
            ],
        }
