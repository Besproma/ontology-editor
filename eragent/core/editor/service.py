"""本体建模编辑器应用服务。"""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from core.editor.models import (
    EditorDomain,
    EditorEntity,
    EditorEntityCategory,
    EditorPropertyCategory,
    EditorPropertyType,
    EditorRelationCategory,
    EditorRelationType,
    EditorTag,
    EditorVersion,
)
from core.editor.repository import EditorRepository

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

    def list_domains(self) -> list[EditorDomain]:
        return self._repo.list_domains()

    def upsert_entity_category(self, payload: dict[str, object]) -> EditorEntityCategory:
        return self._repo.upsert_entity_category(payload)

    def delete_entity_category(self, category_id: str) -> bool:
        return self._repo.deactivate_entity_category(category_id)

    def list_property_categories(self) -> list[EditorPropertyCategory]:
        return self._repo.list_property_categories()

    def list_property_types(self) -> list[EditorPropertyType]:
        return self._repo.list_property_types()

    def upsert_property_category(self, payload: dict[str, object]) -> EditorPropertyCategory:
        return self._repo.upsert_property_category(payload)

    def delete_property_category(self, category_id: str) -> bool:
        return self._repo.deactivate_property_category(category_id)

    def list_business_tags(self) -> list[EditorTag]:
        return self._repo.list_business_tags()

    def upsert_business_tag(self, payload: dict[str, object]) -> EditorTag:
        return self._repo.upsert_business_tag(payload)

    def delete_business_tag(self, tag_id: str) -> bool:
        return self._repo.deactivate_business_tag(tag_id)

    def list_relation_categories(self) -> list[EditorRelationCategory]:
        return self._repo.list_relation_categories()

    def list_relation_types(self) -> list[EditorRelationType]:
        return self._repo.list_relation_types()

    def upsert_relation_category(self, payload: dict[str, object]) -> EditorRelationCategory:
        return self._repo.upsert_relation_category(payload)

    # ------------------------------------------------------------------
    # Templates
    # ------------------------------------------------------------------

    def list_entity_templates(self, skip: int = 0, limit: int = 100) -> list[EditorEntity]:
        return self._repo.list_entity_templates(skip=skip, limit=limit)

    def upsert_entity_template(self, payload: dict[str, object]) -> EditorEntity:
        return self._repo.upsert_entity_template(payload)

    def delete_entity_template(self, template_id: str) -> bool:
        return self._repo.deactivate_entity_template(template_id)

    # ------------------------------------------------------------------
    # Models / Versions
    # ------------------------------------------------------------------

    def list_models(self, skip: int = 0, limit: int = 10) -> list[EditorVersion]:
        return self._repo.list_models(skip=skip, limit=limit)

    def save_model(self, payload: dict[str, object]) -> EditorVersion:
        return self._repo.create_model_snapshot(payload)

    def get_model_detail(self, model_id: str):
        return self._repo.get_model_detail(model_id)

    def import_model(self, payload: dict[str, object]) -> EditorVersion:
        return self._repo.create_imported_model(payload)

    def export_bundle(self, model_id: str) -> tuple[EditorVersion, str]:
        return self._repo.export_bundle(model_id)

    def publish_current_snapshot(self, payload: dict[str, object]) -> tuple[EditorVersion, str, str]:
        return self._repo.publish_current_snapshot(payload)

    def publish_neo4j(self, model_id: str) -> tuple[EditorVersion, str, str]:
        version, filename, cypher = self._repo.publish_saved_model(model_id)
        if version is None:
            raise ValueError("MODEL_NOT_FOUND")
        return version, filename, cypher
